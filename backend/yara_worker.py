"""Private one-shot YARA worker. The parent passes source records and raw bytes over a pipe."""

import json
import re
import resource
import sys

import yara

# Only printable, single literal strings. This rejects include, imports, regular
# expressions, escapes and expensive conditions before entering the native parser.
RULE = re.compile(
    r"\s*rule\s+(?P<name>[a-zA-Z_][a-zA-Z_0-9]{0,62})\s*\{\s*"
    r"strings\s*:\s*\$(?P<var>[a-zA-Z_][a-zA-Z_0-9]{0,62})\s*=\s*"
    r'"[ !#-\[\]-~]{4,128}"(?:\s+nocase)?\s*'
    r"condition\s*:\s*\$(?P=var)\s*\}\s*",
    re.ASCII,
)


def scan() -> list[str]:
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
        if len(source) > 1024 or not RULE.fullmatch(source):
            raise ValueError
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
