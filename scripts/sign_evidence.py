"""Offline signing only. Keep the encrypted PKCS8 key away from the application host."""

import argparse
import getpass
import os
from pathlib import Path

from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from backend import seal
from scripts.verify_evidence import verify


def create(path, data):
    with open(path, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def generate(private, public, password):
    if len(password) < 12 or private.resolve() == public.resolve() or public.exists():
        raise ValueError("Choose new paths and a passphrase of at least 12 bytes")
    key = Ed25519PrivateKey.generate()
    create(
        private,
        key.private_bytes(
            ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.BestAvailableEncryption(password)
        ),
    )
    create(
        public,
        key.public_key().public_bytes(ser.Encoding.PEM, ser.PublicFormat.SubjectPublicKeyInfo),
    )
    return seal.key_id(key.public_key())


def sign(receipt, original, private, password):
    verify(receipt, original)
    key = ser.load_pem_private_key(private.read_bytes(), password)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("Expected Ed25519")
    kid = seal.key_id(key.public_key())
    return dict(
        schema=seal.SCHEMA,
        receipt=receipt,
        key_id=kid,
        signature=key.sign(seal.message(receipt, kid)).hex(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    init = modes.add_parser("init")
    init.add_argument("private", type=Path)
    init.add_argument("public", type=Path)
    stamp = modes.add_parser("sign")
    for name in ["receipt", "original", "private", "output"]:
        stamp.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        password = getpass.getpass("Key passphrase: ").encode()
        if args.mode == "init":
            if password != getpass.getpass("Confirm passphrase: ").encode():
                parser.error("Passphrases differ")
            print(generate(args.private, args.public, password))
        else:
            with args.receipt.open("rb") as source:
                receipt = seal.parse(source.read(seal.MAX_PACKET + 1))
            packet = sign(receipt, args.original, args.private, password)
            output = seal.canonical(packet)
            if len(output) > seal.MAX_PACKET:
                parser.error("Signed packet exceeds 4 MiB")
            create(args.output, output)
            print(receipt["checksum_sha256"])
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
        OSError,
        RecursionError,
    ) as exc:
        parser.error(
            f"Signing failed ({type(exc).__name__}). Check receipt, original, key and new output path."
        )


if __name__ == "__main__":
    main()
