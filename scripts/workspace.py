"""Interactive launcher. Bind storage before importing any application module."""

import argparse
import getpass
import hashlib
import json
import os
import re
import socket
import sys
import warnings
from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

ROOT = Path(__file__).resolve().parents[1]
MARKER = "sentinel-workspace.json"


def password(username, translate):
    prompt = translate("New passphrase (15–128 characters)", "عبارة مرور جديدة من 15 إلى 128 محرفاً")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        first = getpass.getpass(prompt + " › ")
        if (
            not 15 <= len(first) <= 128
            or len(set(first.strip())) < 5
            or first.strip().casefold() == username.casefold()
        ):
            raise ValueError(
                translate("Use a longer, unique passphrase", "اختر عبارة مرور أطول وفريدة")
            )
        if getpass.getpass(translate("Repeat passphrase", "كرر عبارة المرور") + " › ") != first:
            raise ValueError(translate("Passphrases differ", "عبارتا المرور غير متطابقتين"))
        return first


def database(kind):
    if kind == "sqlite":
        os.environ.pop("DATABASE_URL", None)
        return "sqlite"
    if kind == "postgresql":
        try:
            url = make_url(os.environ.get("DATABASE_URL", ""))
            if (
                url.drivername == "postgresql+psycopg"
                and url.host in {"localhost", "127.0.0.1", "::1"}
                and url.database
                and url.database not in {"postgres", "template0", "template1"}
                and not url.query
            ):
                identity = [url.host, url.port or 5432, url.database]
                return hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        except (SQLAlchemyError, ValueError):
            pass
    raise ValueError(
        "Select SQLite or set DATABASE_URL for a dedicated local postgresql+psycopg database · راجع دليل قاعدة البيانات"
    )


def regular(path):
    return path.is_file() and not path.is_symlink()


def check_port(port):
    """Use the server's POSIX restart semantics while still rejecting an active listener."""
    if not 1024 <= port <= 65535:
        raise ValueError("Port 1024–65535")
    with socket.socket() as probe:
        if os.name == "posix":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", port))
        probe.listen(1)


def run(args):
    if not regular(ROOT / "frontend/dist/index.html"):
        raise ValueError("Build the console first · ابنِ الواجهة أولاً")
    default = Path.home() / "Cyber-Sentinel" / "workspace"
    requested = args.data or input(f"Workspace folder · مجلد العمل [{default}] › ").strip()
    path = Path(requested or default).expanduser()
    if path.is_symlink() or ROOT in path.resolve().parents or path.resolve() == ROOT:
        raise ValueError(
            "Choose a private folder outside the source · اختر مجلداً خاصاً خارج المشروع"
        )
    path = path.resolve()
    marker = path / MARKER
    existing = path.exists()
    if existing:
        if not regular(marker) or marker.stat().st_size > 1024:
            raise ValueError(
                "Choose a new folder or a wizard workspace · اختر مساراً جديداً أو مساحة أنشأها المعالج"
            )
        config = json.loads(marker.read_text(encoding="utf8"))
        if not isinstance(config, dict) or config.get("language") not in ("ar", "en"):
            raise ValueError("Invalid workspace · إعداد غير صالح")
        lang, kind = config["language"], config.get("database")
        if database(kind) != config.get("target") or (
            kind == "sqlite" and not regular(path / "sentinel.sqlite")
        ):
            raise ValueError("Wrong storage target · تحقق من مخزن البيانات")
    else:
        if args.check:
            raise ValueError("Missing workspace · لم يتم العثور على المساحة")
        lang = input("Language · اللغة [en/ar] › ").strip().lower() or "en"
        if lang not in {"ar", "en"}:
            raise ValueError("Use en or ar · أدخل ar أو en")

    def tr(en, ar):
        return ar if lang == "ar" else en

    if not (args.check or args.setup_only):
        check_port(args.port)
    if not existing:
        kind = (
            input(tr("Database", "قاعدة البيانات") + " [sqlite/postgresql] › ").strip() or "sqlite"
        )
        config = dict(language=lang, database=kind, target=database(kind))
        name = input(tr("Administrator name", "اسم المدير") + " › ").strip()
        if not re.fullmatch(r"[\w.-]{1,64}", name):
            raise ValueError(
                tr(
                    "Use letters, digits, dot, dash or underscore",
                    "استخدم حروفاً أو أرقاماً أو . أو - أو _",
                )
            )
        secret = password(name, tr)
        mode = (
            input(
                tr("1 · Empty   2 · Synthetic training", "1 · فارغة   2 · تدريب اصطناعي")
                + " [1/2] › "
            ).strip()
            or "1"
        )
        if mode not in ("1", "2"):
            raise ValueError("1 / 2")
        path.mkdir(mode=0o700, parents=True)
    os.environ.update(SENTINEL_DATA=str(path), SECURE_COOKIE="0")
    from backend import auth, db, lab, pipeline

    if not existing:
        if inspect(db.engine).get_table_names():
            raise ValueError(tr("Select an empty, dedicated database", "اختر قاعدة فارغة ومخصصة"))
        db.migrate()
        with db.Session(db.engine) as session, session.begin():
            pipeline.initialize(session)
            if session.scalar(select(db.User.id).limit(1)):
                raise ValueError("Already initialized")
            user = db.User(username=name, role=auth.ADMIN, password_hash=auth.password(secret))
            del secret
            session.add(user)
            db.audit(session, name, "initialize", "workspace")
            if mode == "2":
                lab.seed(session, user)
        with marker.open("x", encoding="utf8") as stream:
            json.dump(config, stream)
    with db.Session(db.engine) as session:
        admin = session.scalar(
            select(db.User.id).where(db.User.enabled.is_(True), db.User.role == auth.ADMIN).limit(1)
        )
        if not admin or not db.check_audit(session):
            raise ValueError(
                tr("Check the administrator and audit chain", "تحقق من المدير وسلسلة التدقيق")
            )
    print(
        tr(
            "Ready · administrator, audit and console checked",
            "جاهز · تم فحص المدير والتدقيق والواجهة",
        ),
        flush=True,
    )
    if not args.check and not args.setup_only:
        import uvicorn

        print(
            f"http://127.0.0.1:{args.port}/?lang={lang} · Control+C " + tr("to stop", "للإيقاف"),
            flush=True,
        )
        uvicorn.run("backend.main:app", host="127.0.0.1", port=args.port, access_log=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", help="New directory or existing wizard workspace")
    parser.add_argument("--port", type=int, default=8765)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--setup-only", action="store_true")
    group.add_argument("--check", action="store_true")
    os.umask(0o077)
    try:
        run(parser.parse_args())
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        sys.exit("Use a private interactive terminal · استخدم نافذة طرفية خاصة")
    except (OSError, SQLAlchemyError):
        sys.exit("Check storage, database and port · تحقق من المجلد والقاعدة والمنفذ")
    except ValueError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
