"""Only throw-away encrypted keys and locally generated evidence enter these tests."""

import copy
import json
import os
import secrets
import subprocess
import sys

import pytest

from backend import db, seal
from scripts import sign_evidence


@pytest.fixture()
def signed(api, tmp_path, monkeypatch):
    monkeypatch.setenv("SENTINEL_TRUST_DIR", str(tmp_path / "trusted"))
    directory = tmp_path / "trusted"
    directory.mkdir()
    key = tmp_path / "private.pem"
    pub = directory / "approved.pem"
    pw = secrets.token_bytes(32)
    signer = sign_evidence.generate(key, pub, pw)
    assert key.stat().st_mode & 0o077 == 0
    with pytest.raises(FileExistsError):
        sign_evidence.generate(key, tmp_path / "other.pem", pw)
    original = tmp_path / "copy"
    original.write_bytes("قراءة محلية".encode())
    api.post("incidents", json={"title": "training"}).raise_for_status()
    api.post(
        "evidence?incident_id=1&source=vault", files={"file": ("file", original.read_bytes())}
    ).raise_for_status()
    receipt = api.get("evidence/1/manifest").raise_for_status().json()
    packet = sign_evidence.sign(receipt, original, key, pw)
    assert packet["key_id"] == signer
    return packet, original, pub


def test_independent(tmp_path, signed):
    packet, original, pub = signed
    source = tmp_path / "signed.json"
    source.write_bytes(seal.canonical(packet))
    command = [sys.executable, "-m", "scripts.check_signature", source, original]
    env = dict(os.environ, SENTINEL_DATA=str(tmp_path / "unused"))
    for args, status, code in [
        ([], "untrusted", 3),
        (["--trust", pub], "valid", 0),
        (["--trust", pub, "--latest", "0" * 64], "failed", 1),
    ]:
        result = subprocess.run(command + args, capture_output=True, env=env)
        assert result.returncode == code and json.loads(result.stdout)["status"] == status
    assert not (tmp_path / "unused").exists()
    assert seal.inspect(packet["receipt"], original, [pub])["status"] == "unsigned"
    assert seal.inspect({"receipt": packet["receipt"]}, original, [pub])["status"] == "failed"
    with pytest.raises(ValueError):
        seal.parse(b'{"schema":"x","schema":"y"}')


def test_tampering(signed, tmp_path):
    packet, original, pub = signed
    wrong = tmp_path / "wrong.pem"
    sign_evidence.generate(tmp_path / "other.key", wrong, secrets.token_bytes(32))
    assert seal.inspect(packet, original, [wrong])["status"] == "untrusted"
    for key, value in (
        ("source", "other"),
        ("evidence_id", 2),
        ("incident_id", 2),
        ("custody", []),
        ("chain_head", "0" * 64),
    ):
        changed = copy.deepcopy(packet)
        changed["receipt"][key] = value
        receipt = changed["receipt"]
        receipt.pop("checksum_sha256")
        receipt["checksum_sha256"] = db.signed("", receipt)
        assert seal.inspect(changed, original, [pub])["status"] == "failed"
    assert seal.inspect(dict(packet, signature="0" * 128), original, [pub])["status"] == "failed"
    assert seal.inspect(dict(packet, key_id="0" * 64), original, [pub])["status"] == "untrusted"
    assert seal.inspect(dict(packet, public=pub.read_text()), original, [])["status"] == "failed"
    original.write_bytes(b"edited")
    assert seal.inspect(packet, original, [pub])["status"] == "failed"


def test_service_attaches_only_current_and_trusted(api, signed):
    packet, original, pub = signed
    path = "evidence/1/signature"

    def post():
        return (
            api.post(path, files={"file": ("signed.json", seal.canonical(packet))})
            .raise_for_status()
            .json()
        )

    assert api.get(path).json()["status"] == "unsigned"
    assert post()["status"] == "valid"
    assert api.get(path).json()["status"] == "valid"
    assert api.post(path, files={"file": ("bad", b"invalid")}).json()["status"] == "failed"
    saved = pub.read_bytes()
    pub.unlink()
    assert api.get(path).json()["status"] == "untrusted"
    assert post()["status"] == "untrusted"
    pub.write_bytes(saved)
    api.post("evidence/1/verify", json={}).raise_for_status()
    assert api.get(path).json()["status"] == "failed"
    assert post()["reason"] == "checkpoint_mismatch"
    latest = api.get("evidence/1/manifest").json()["checksum_sha256"]
    assert seal.inspect(packet, original, [pub])["status"] == "valid"
    assert seal.inspect(packet, original, [pub], latest)["reason"] == "checkpoint_mismatch"
    api.patch(
        "incidents/1/access", json={"manager": None, "readers": [], "editors": []}
    ).raise_for_status()
    with db.Session(db.engine) as session, session.begin():
        user = session.get(db.User, 1)
        user.role = "Incident Responder"
    assert api.get(path).status_code == 404
    assert api.post(path, files={"file": ("packet", seal.canonical(packet))}).status_code == 404


def test_uncertain_evidence_commit(api, monkeypatch):
    api.post("incidents", json={"title": "check"}).raise_for_status()
    base = db.Session.commit

    def lost(session):
        base(session)
        if session.info.get("pending"):
            raise db.sa.exc.OperationalError("COMMIT", None, RuntimeError("lost reply"))

    monkeypatch.setattr(db.Session, "commit", lost)
    reply = api.post("evidence?incident_id=1&source=training", files={"file": ("lab", b"original")})
    assert reply.status_code == 503
    with db.Session(db.engine) as session:
        row = session.get(db.Evidence, 1)
        assert (db.DATA / row.blob).read_bytes() == b"original"
        assert db.check_audit(session)


def test_denylist_overrides_trust_and_latest_required(signed, tmp_path, monkeypatch, api):
    packet, original, pub = signed
    source = tmp_path / "signed.json"
    source.write_bytes(seal.canonical(packet))
    cmd = [
        sys.executable,
        "-m",
        "scripts.check_signature",
        source,
        original,
        "--trust",
        pub,
        "--require-latest",
    ]
    assert subprocess.run(cmd, capture_output=True).returncode == 2
    cmd.extend(["--latest", packet["receipt"]["checksum_sha256"]])
    assert subprocess.run(cmd, capture_output=True).returncode == 0
    result = subprocess.run([*cmd, "--revoke", packet["key_id"]], capture_output=True)
    assert result.returncode == 3 and json.loads(result.stdout)["reason"] == "revoked"
    monkeypatch.setenv("SENTINEL_REVOKED_KEYS", packet["key_id"])
    response = api.post("evidence/1/signature", files={"file": ("packet", source.read_bytes())})
    assert response.json()["reason"] == "revoked"
    monkeypatch.setenv("SENTINEL_REVOKED_KEYS", "invalid")
    assert (
        api.post("evidence/1/signature", files={"file": ("packet", source.read_bytes())}).json()[
            "status"
        ]
        == "failed"
    )
