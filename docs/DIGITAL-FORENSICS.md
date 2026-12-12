# Evidence custody and static inspection

The local custody hash chain and receipt remain compatible with older evidence. Add an [independently signed checkpoint](SIGNING.md) to bind the receipt to a signer. The server checks the [case membership](PERMISSION-MATRIX.md) on every manifest, signature, transfer and verification request.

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

## Independent manifest verification

An authorized user may download `GET /api/v1/evidence/{id}/manifest`. The `sentinel-custody-1` receipt includes case and evidence identifiers, size, SHA-256 and SHA-512 intake values, source, owner, the ordered custody array, its final digest and a checksum over that document. The checksum is computed over the canonical, sorted, compact ASCII JSON representation before adding `checksum_sha256`. Keep a copy of this checksum in an independent trusted location at export time.

The standalone verifier requires Python 3. Run it in the checkout with the protected receipt and your authorized original.

```sh
python3 scripts/verify_evidence.py manifest.json
python3 scripts/verify_evidence.py manifest.json path/to/original --anchor "$TRUSTED_CHECKSUM"
```

The first invocation checks the receipt structure, digest continuity, ownership transfers and case binding. The second also compares the independent anchor and streams the original file through both modern digests. Verify the output fields `file_checked`, `anchor_checked` and `last_recorded_verification`. A valid chain can record a failed verification. A new custody action changes the manifest checksum, so preserve successive dated receipts separately. Anyone controlling the storage and the anchor can replace both. No legal forensic certification follows from a match.

## Static file analysis

The **File Analysis** screen stores the local result and original filename. This path does not create a custody record or save a separate evidence blob. Files must fit within 1 byte to 8 MiB. [analysis.static](../backend/analysis.py) measures byte-frequency Shannon entropy in bits per byte. At least 1,024 bytes and 7.5 bits per byte trigger a review hint. Compression is a common benign explanation.

Type hints come from magic bytes and bounded header fields. Examples include PE machine and section count, ELF class and machine, and little-endian Mach-O command count. The PE parser bounds section tables to 96 entries and compares offsets and raw sizes to file length. It highlights a section flagged writable and executable for manual review, without inferring intent. The EVTX signature supplies a declared chunk count. Inputs of at least 4 KiB get a peak block entropy and count of blocks reaching 7.5 bits per byte over complete nonoverlapping 4 KiB blocks only. No deep validation, execution, unpacking or signature verification occurs. See [Microsoft PE section layout](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) and [the EVTX format notes](https://github.com/libyal/libevtx/blob/main/documentation/Windows%20XML%20Event%20Log%20%28EVTX%29.asciidoc). The strings field admits at most 16 known section labels, generic copyright/license markers and lab identifiers from the first 256 KiB. It deliberately excludes arbitrary printable content.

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

Use one named rule with 1–8 distinct variables holding 4–128 character printable ASCII literals. The supported [YARA string modifiers and conditions](https://yara.readthedocs.io/en/stable/writingrules.html) include `ascii`, `wide`, `nocase` and `fullword`. Each modifier may appear at most once per declaration. Use one variable as the entire condition for a single declaration, or `any of them`, `all of them` or a positive integer threshold up to the number of declared variables.

```yara
rule LabPair {
    strings:
        $a = "Review" nocase fullword
        $b = "Scope" wide ascii
    condition:
        2 of them
}
```

The original example above matches harmless ASCII bytes `review. Scope` and declines `reviews Scope` because of the first word boundary. Avoid escapes and double quotes inside the literal. Imports, includes, regular expressions, comments, metadata blocks and additional conditions are unsupported. Supply the source and license separately. A content hash identifies the version. Do not redistribute rules with unspecified rights.

[The one-shot worker](../backend/yara_worker.py) applies the restricted grammar before calling [yara-python](https://yara.readthedocs.io/en/stable/yarapython.html) with includes disabled. The parent passes bytes through stdin. Active scans support up to 32 rules of at most 1,024 characters each. Duplicate rule names, rejected syntax or worker failures stop analysis. Matching has a two-second engine timeout, a three-second CPU limit and five-second subprocess timeout. Linux also sets a 384 MiB address-space ceiling. macOS rejected equivalent hard limits during local testing, so the macOS path relies on input caps and time limits. This subprocess runs under the same operating system user and is not a complete sandbox.

A match indicates that literal content was found. Absence of a match gives no safety guarantee. Reproduce the local checks with `uv run pytest tests/test_analysis.py tests/test_pro_analysis.py`.
