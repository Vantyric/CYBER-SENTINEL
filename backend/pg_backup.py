"""Offline PostgreSQL logical snapshots. Only application metadata selects tables and columns."""

import hashlib
import json
from pathlib import Path

from psycopg import sql
from sqlalchemy import inspect, select, text

from . import backup, db

FORMAT = "cyber-sentinel-pg-copy-1"


def tables():
    return [t for t in db.Base.metadata.sorted_tables if t.name != "sessions"]


def verify_schema(conn):
    inspector = inspect(conn)
    if set(inspector.get_table_names(schema="public")) != set(db.Base.metadata.tables) | {
        "alembic_version"
    }:
        raise ValueError("Use a dedicated, migrated public schema")
    for t in db.Base.metadata.sorted_tables:
        if {c["name"] for c in inspector.get_columns(t.name, schema="public")} != set(
            t.columns.keys()
        ):
            raise ValueError("Unexpected table layout")
    return conn.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()


def projection(table):
    cols = sql.SQL(",").join(sql.Identifier(c.name) for c in table.columns)
    keys = sql.SQL(",").join(sql.Identifier(c.name) for c in table.primary_key.columns)
    identifier = sql.Identifier("public", table.name)
    out = sql.SQL(
        "COPY (SELECT {} FROM {} ORDER BY {}) TO STDOUT WITH (FORMAT text, ENCODING 'UTF8')"
    ).format(cols, identifier, keys)
    inp = sql.SQL("COPY {} ({}) FROM STDIN WITH (FORMAT text, ENCODING 'UTF8')").format(
        identifier, cols
    )
    return out, inp


def export_table(cursor, table, stream=None):
    digest = hashlib.sha256()
    count = 0
    with cursor.copy(projection(table)[0]) as copy:
        for part in copy:
            digest.update(part)
            # COPY text escapes literal newlines inside column values.
            count += bytes(part).count(b"\n")
            if stream is not None:
                stream.write(part)
    return {"sha256": digest.hexdigest(), "rows": count}


def evidence(conn):
    return backup.evidence_map(conn.execute(select(db.Evidence.blob, db.Evidence.data)))


def summary(manifest):
    return {
        "revision": manifest["revision"],
        "tables": len(manifest["tables"]),
        "rows": {k: v["rows"] for k, v in manifest["tables"].items()},
        "blobs": len(manifest["blobs"]),
    }


def snapshot(target: Path):
    if db.engine.name != "postgresql":
        raise ValueError("Configure PostgreSQL DATABASE_URL")
    with backup.private_destination(target), db.engine.begin() as conn:
        conn.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        conn.execute(text("SET LOCAL search_path = public"))
        revision = verify_schema(conn)
        backup.reject_pending_imports(conn.scalars(select(db.Attempt.data)))
        manifest = {
            "format": FORMAT,
            "revision": revision,
            "tables": {},
            "blobs": evidence(conn),
        }
        with conn.connection.driver_connection.cursor() as cur:
            for table in tables():
                with (target / (table.name + ".copy")).open("xb") as f:
                    manifest["tables"][table.name] = export_table(cur, table, f)
        for name, expected in manifest["blobs"].items():
            backup.copy_verified(db.DATA / name, target / name, expected)
        (target / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2))
    return {**summary(manifest), "manifest_sha256": backup.fingerprint(target / "manifest.json")}


def restore(source: Path, target: Path):
    """Require an empty, migrated destination and a new evidence directory."""
    if db.engine.name != "postgresql":
        raise ValueError("Configure PostgreSQL DATABASE_URL")
    manifest = json.loads(backup.regular(source / "manifest.json").read_text())
    if manifest.get("format") != FORMAT or set(manifest["tables"]) != {t.name for t in tables()}:
        raise ValueError("Wrong snapshot format or table inventory")
    with backup.private_destination(target), db.engine.begin() as conn:
        conn.execute(text("SET LOCAL search_path = public"))
        conn.execute(text("SET LOCAL lock_timeout = '5s'"))
        if verify_schema(conn) != manifest["revision"]:
            raise ValueError("Migrate an empty database to the same revision")
        with conn.connection.driver_connection.cursor() as cur:
            for t in db.Base.metadata.sorted_tables:
                cur.execute(
                    sql.SQL("LOCK TABLE {} IN ACCESS EXCLUSIVE MODE").format(
                        sql.Identifier("public", t.name)
                    )
                )
                if conn.execute(select(t).limit(1)).first():
                    raise ValueError("Refusing a non-empty database")
            for t in tables():
                src = backup.regular(source / (t.name + ".copy"))
                digest = hashlib.sha256()
                with src.open("rb") as f, cur.copy(projection(t)[1]) as copy:
                    while block := f.read(1024**2):
                        digest.update(block)
                        copy.write(block)
                expected = manifest["tables"][t.name]
                if digest.hexdigest() != expected["sha256"] or export_table(cur, t) != expected:
                    raise ValueError("Table content mismatch")
                if "id" in t.c and t.autoincrement_column is t.c.id:
                    seq = conn.scalar(
                        text("SELECT pg_get_serial_sequence(:name, 'id')"),
                        {"name": "public." + t.name},
                    )
                    if seq != "public." + t.name + "_id_seq":
                        raise ValueError("Unexpected ID sequence")
                    next_id = 1 + (conn.scalar(select(db.sa.func.max(t.c.id))) or 0)
                    cur.execute(
                        sql.SQL("ALTER SEQUENCE {} RESTART WITH {}").format(
                            sql.Identifier("public", t.name + "_id_seq"), sql.Literal(next_id)
                        )
                    )
        backup.reject_pending_imports(conn.scalars(select(db.Attempt.data)))
        files = evidence(conn)
        if manifest["blobs"] != files:
            raise ValueError("Evidence inventory mismatch")
        for name, expected in files.items():
            backup.copy_verified(source / name, target / name, expected)
        with db.Session(bind=conn) as session:
            if not db.check_audit(session):
                raise ValueError("Audit verification failed")
    return summary(manifest)
