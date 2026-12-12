# Evidence custody and static inspection

The lab distinguishes a retained evidence copy from a one-off analysis. Only use harmless files you are authorized to handle. For a case, preserve the source outside the workspace and document its acquisition separately. The platform does not establish lawful acquisition or admissibility.

## Case exercise

1. With training data loaded, open the **Sign-in sequence on auth-01** incident. Locate **receipt.txt** and compare its incident reference, owner and intake source to the case timeline.
2. Run the integrity check as an authorized responder, forensics analyst or administrator. Review the new entry, its UTC time and its outcome. A matching digest only confirms consistency with the recorded copy.
3. Compare the digest with an independently computed value for the same bytes. The fixture has no trailing newline.

```sh
printf %s 'Authorized synthetic case receipt' | shasum -a 256
```

4. Record the result in the case. Escalate a mismatch and preserve both records. Avoid overwriting the original, rehashing in place or treating a newly imported copy as a repair.
5. Keep the exported case report and the full evidence copy under the same access controls as the source. A report does not replace the retained file.

## What is stored

[operations.upload](../backend/operations.py) writes an exclusive, randomly named copy in the configured data directory with POSIX mode 0600. The supplied filename is display metadata. The evidence row holds the original label, size, type hint, case, source, owner, timestamp and hashes. Use SHA-256 or SHA-512 for modern comparisons. MD5 and SHA-1 support historical lookups only.

Each custody record carries the previous digest into the next SHA-256 calculation over canonical JSON. The field called `signature` is an unkeyed hash. The application records intake, transfers and verification. Use **Transfer** to record the previous and new owner. The recipient must confirm a handoff separately. Verification checks the chain and compares the current regular file's size and SHA-256 with intake. An administrator with storage access could replace data and recompute the chain, truncate history or restore old state. Maintain independent, protected records when integrity matters. Back up the database and blob directory together. No immutable storage, certified timestamping or disk encryption is provided by this logic.

## Static file analysis

The **File Analysis** screen stores the local result and original filename. This path does not create a custody record or save a separate evidence blob. Files must fit within 1 byte to 8 MiB. [analysis.static](../backend/analysis.py) measures byte-frequency Shannon entropy in bits per byte. At least 1,024 bytes and 7.5 bits per byte trigger a review hint. Compression is a common benign explanation.

Type hints come from magic bytes and bounded header fields. Examples include PE machine and section count, ELF class and machine, and little-endian Mach-O command count. No deep validation, execution, unpacking or signature verification occurs. The strings field admits at most 16 known section labels, generic copyright/license markers and lab identifiers from the first 256 KiB. It deliberately excludes arbitrary printable content.

## Restricted YARA

The built-in harmless example matches the ASCII text in the synthetic marker file.

```yara
rule LabMarker {
    strings:
        $a = "SENTINEL_TEST"
    condition:
        $a
}
```

Author a rule with a distinct name, one 4–128 character printable ASCII literal, optional `nocase` and that variable as its entire condition. Avoid escapes and double quotes inside the literal. Imports, includes, regular expressions, comments, metadata blocks and additional conditions are unsupported. Supply the source and license separately. A content hash identifies the version. Do not redistribute rules with unspecified rights.

[The one-shot worker](../backend/yara_worker.py) applies the restricted grammar before calling [yara-python](https://yara.readthedocs.io/en/stable/yarapython.html) with includes disabled. The parent passes bytes through stdin. Active scans support up to 32 rules of at most 1,024 characters each. Duplicate rule names, rejected syntax or worker failures stop analysis. Matching has a two-second engine timeout, a three-second CPU limit and five-second subprocess timeout. Linux also sets a 384 MiB address-space ceiling. macOS rejected equivalent hard limits during local testing, so the macOS path relies on input caps and time limits. This subprocess runs under the same operating system user and is not a complete sandbox.

A match indicates that literal content was found. Absence of a match gives no safety guarantee. Reproduce the local checks with `uv run pytest tests/test_analysis.py`.
