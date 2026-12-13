"""Private one-shot YARA worker. The parent passes source records and raw bytes over a pipe."""

import json
import re
import sys

if sys.platform != "win32":
    import resource

import yara

# Consume one declaration at a time. Only a full match of this tiny grammar
# reaches libyara. Imports, includes, regexes, escapes and loops are excluded.
_NAME = r"[A-Za-z_][A-Za-z_0-9]{0,62}"
_HEADER = re.compile(r"\s*rule\s+" + _NAME + r"\s*\{\s*strings\s*:\s*", re.ASCII)
_STRING = re.compile(
    r"\$(" + _NAME + r')\s*=\s*"[ !#-\[\]-~]{4,128}"'
    r"((?:\s+(?:ascii|wide|nocase|fullword)\b){0,4})\s*",
    re.ASCII,
)
_CONDITION = re.compile(
    r"condition\s*:\s*(?:\$(" + _NAME + r")|(any|all|[1-8])\s+of\s+them)\s*\}\s*",
    re.ASCII,
)


def validate(source: str) -> None:
    header = _HEADER.match(source)
    if not header or len(source) > 1024:
        raise ValueError
    pos = header.end()
    seen = set()
    while item := _STRING.match(source, pos):
        modifiers = item[2].split()
        if len(seen) == 8 or item[1] in seen or len(set(modifiers)) != len(modifiers):
            raise ValueError
        seen.add(item[1])
        pos = item.end()
    condition = _CONDITION.fullmatch(source, pos)
    if not seen or not condition:
        raise ValueError
    if condition[1] and seen != {condition[1]}:
        raise ValueError
    if condition[2] and condition[2].isdigit() and int(condition[2]) > len(seen):
        raise ValueError


def scan() -> list[str]:
    if sys.platform == "win32":
        from backend.worker_limits import windows_limits

        windows_limits(3, 384)
    else:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        limit = 384 * 1024**2
        # Darwin can reject address and data limits completely. There we rely
        # on CPU, time, restricted syntax and explicit input caps.
        if sys.platform == "linux":
            _, hard = resource.getrlimit(resource.RLIMIT_AS)
            if hard != resource.RLIM_INFINITY:
                limit = min(hard, limit)
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    definitions = json.loads(sys.stdin.buffer.readline(128 * 1024))
    if not isinstance(definitions, list) or not 1 <= len(definitions) <= 32:
        raise ValueError
    for source in definitions:
        validate(source)
    rules = yara.compile(source="\n".join(definitions), includes=False)
    data = sys.stdin.buffer.read(8 * 1024**2 + 1)
    if len(data) > 8 * 1024**2:
        raise ValueError
    return [m.rule for m in rules.match(data=data, timeout=2, fast=True)]


if __name__ == "__main__":
    try:
        print(json.dumps(scan()))
    except (ValueError, TypeError, yara.SyntaxError):
        sys.exit(2)
    except (OSError, yara.Error, MemoryError):
        # Import failure, native timeout or unavailable OS limits. Do not
        # return source, input bytes or exception details through the API.
        sys.exit(3)
