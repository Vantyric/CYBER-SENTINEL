"""Commands for the trusted local operator. Stop the service before offline writes."""

import json
import secrets
import subprocess
import sys
from pathlib import Path

import typer
from sqlalchemy import select

from . import analysis, auth, backup, db, engine, lab, pipeline, search

app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)


def output(obj):
    typer.echo(json.dumps(obj, ensure_ascii=False, indent=2))


def read(path, cap=8 * 1024**2):
    with path.open("rb") as f:
        data = f.read(cap + 1)
    if len(data) > cap:
        raise typer.BadParameter("Input exceeds limit")
    return data


def operator(session, name):
    u = session.scalar(
        select(db.User).where(
            db.User.username == name, db.User.enabled.is_(True), db.User.role == auth.ADMIN
        )
    )
    if not u:
        raise typer.BadParameter("Identify an enabled local administrator")
    return u


@app.command()
def init(username: str = typer.Option(...), demo: bool = False):
    """Create an empty workspace and write a one-time random credential to the terminal."""
    db.migrate()
    with db.Session(db.engine) as s, s.begin():
        pipeline.initialize(s)
        if s.scalar(select(db.User.id).limit(1)):
            raise typer.BadParameter("Workspace already initialized")
        key = secrets.token_urlsafe(24)
        user = db.User(username=username, role=auth.ADMIN, password_hash=auth.password(key))
        s.add(user)
        db.audit(s, username, "initialize", "workspace")
        if demo:
            lab.seed(s, user)
    output({"username": username, "password": key})


@app.command()
def demo(admin: str = typer.Option(...)):
    """Load the 30 synthetic exercises into an empty, initialized database."""
    with db.Session(db.engine) as s, s.begin():
        output(lab.seed(s, operator(s, admin)))
        db.audit(s, admin, "demo", "workspace")


@app.command()
def ingest(path: Path, admin: str = typer.Option(...), format: str = "auto"):
    """Import a bounded local log file into the configured workspace."""
    with db.Session(db.engine) as s, s.begin():
        operator(s, admin)
        result = pipeline.ingest(s, read(path, 10485760), format)
        db.audit(s, admin, "cli.ingest", result["accepted"])
        output(result)


@app.command()
def pcap(path: Path):
    """List bounded packet metadata without retaining a copy."""
    output(analysis.pcap(read(path)))


@app.command()
def hashes(path: Path):
    """Print comparison digests for a local copy."""
    output(analysis.hashes(read(path)))


@app.command()
def rule(path: Path):
    """Validate a restricted Sigma selection."""
    output(engine.sigma(read(path, 32768).decode()))


@app.command()
def report(hours: int = typer.Option(24, min=1, max=87600)):
    """Write a SOC summary as JSON to stdout."""
    with db.Session(db.engine) as s:
        output(search.overview(s, hours))


@app.command()
def status():
    """Verify DB access, migrations and audit continuity."""
    with db.Session(db.engine) as s:
        output(
            dict(
                database=db.engine.name,
                events=search.count(s, db.Event),
                audit_valid=db.check_audit(s),
                console=(db.ROOT / "frontend/dist/index.html").exists(),
            )
        )


@app.command("pg-backup")
def save_pg(target: Path):
    """Snapshot the stopped PostgreSQL workspace and its evidence into a new directory."""
    from . import pg_backup

    output(pg_backup.snapshot(target))


@app.command("pg-restore")
def restore_pg(source: Path, target: Path, database: str = typer.Option(...)):
    """Restore to an empty PostgreSQL database. Confirm the destination database name explicitly."""
    from . import pg_backup

    if db.engine.name != "postgresql" or not database or database != db.engine.url.database:
        raise typer.BadParameter("Supply the exact destination database name")
    if target.exists():
        raise typer.BadParameter("Use a new vault directory")
    from sqlalchemy import inspect

    if inspect(db.engine).get_table_names(schema="public"):
        raise typer.BadParameter("Restore into a new empty database")
    db.migrate()
    output(pg_backup.restore(source, target))


@app.command("backup")
def save(target: Path):
    """Snapshot SQLite and evidence to a new private directory while stopped."""
    output({"files": backup.snapshot(target)})


@app.command("restore")
def recover(source: Path, target: Path):
    """Verify a trusted snapshot and restore to a new directory only."""
    output({"files": backup.restore(source, target)})


@app.command()
def test():
    """Run the backend suite in a developer installation."""
    raise typer.Exit(subprocess.call([sys.executable, "-m", "pytest"], cwd=db.ROOT))


@app.command()
def upgrade():
    """Upgrade a stopped, restored SQLite copy from the follow-up release."""
    if db.engine.name != "sqlite" or not (db.DATA / "sentinel.sqlite").is_file():
        raise typer.BadParameter("Select a restored local SQLite copy")
    db.migrate()
    with db.Session(db.engine) as s, s.begin():
        if not db.check_audit(s):
            raise typer.BadParameter("Audit mismatch")
        pipeline.initialize(s)
        db.audit(s, "operator", "upgrade", "1.0.0")


@app.command()
def serve(port: int = typer.Option(8765, min=1024, max=65535)):
    """Run the service on the local interface."""
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=port, access_log=False)


if __name__ == "__main__":
    app()
