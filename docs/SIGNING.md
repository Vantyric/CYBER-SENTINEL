# Independent evidence checkpoints · توقيع الأدلة

## From intake to review

1. In **Evidence**, intake an authorized original against a case. Verify the vault file, review the custody history, then download the latest **custody manifest**. Verification itself appends a custody entry. Keep the authorized original outside the app.
2. On a separately controlled signing machine, use this source release and its frozen environment. Put the original and receipt in private storage outside Git. Inspect identities and provenance before signing. The signer checks the chain and both file hashes. It uses [cryptography Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/) with an encrypted PKCS8 key. Use a strong, unique passphrase through the interactive prompt. The example assumes a private mounted directory chosen by the operator.

```sh
D=/Volumes/PrivateEvidence
uv run --frozen python -m scripts.sign_evidence init "$D/key.pem" "$D/reviewer.pem"
uv run --frozen python -m scripts.sign_evidence sign "$D/receipt.json" "$D/original" "$D/key.pem" "$D/signed.json"
```

The first command refuses existing paths. Preserve the printed SHA-256 fingerprint of the 32 raw public key bytes through an independent channel. The second prints the receipt checksum. Store the newest checksum for each workspace, case and exhibit in a separate controlled ledger. Back up the encrypted private key and its recovery information separately. Never provide that key or its passphrase to the service.

3. On the review machine obtain the public PEM independently, confirm its fingerprint with the custodian and supply that trusted file explicitly. No server, API, application database, login or network is required after installing dependencies. The review code uses Python and the locked cryptography library. For the second example set `LATEST` to the 64 hex characters from the independent ledger.

```sh
uv run --frozen python -m scripts.check_signature "$D/signed.json" "$D/original" --trust "$D/reviewer.pem"
uv run --frozen python -m scripts.check_signature "$D/signed.json" "$D/original" --trust "$D/reviewer.pem" --latest "${LATEST:?}"
```

4. Optional console verification. Before starting the app set `SENTINEL_TRUST_DIR` to an operator-controlled directory containing **only approved public** `*.pem` files. Protect it from changes by service users. In Evidence, open the record and attach the signed JSON. A valid packet matching the current vault bytes and the exact current receipt saves the detached proof and an audit record. Failed attempts leave a prior proof intact. Every status request checks the current trust directory. An added transfer or verification invalidates the prior proof for the current head. Re-export and sign the latest checkpoint. Keep prior packets separately. Account grants are described in [case permissions](PERMISSION-MATRIX.md).

| Output | Exit | Interpretation |
|---|---|---|
| valid · صحيح | 0 | Original, receipt chain and Ed25519 match an explicitly trusted key and any required checkpoint |
| failed · فاشل | 1 | Malformed packet, changed contents, wrong signature or checkpoint mismatch |
| unsigned · غير موقّع | 2 | Original legacy receipt with no signed envelope. A console entry with no proof has this status without performing a file check |
| untrusted · غير موثوق | 3 | No independently approved matching key. Authenticity unresolved |

## Format and trust

The UTF-8 JSON envelope (4 MiB maximum) has exactly `schema`, `receipt`, `key_id`, `signature`. Reject duplicate keys. The signature is 128 lowercase hex characters over the other three fields serialized using Python JSON with sorted keys, ASCII escaping, no whitespace separators and no NaN. The domain is `sentinel-ed25519-1`. The signed object includes the entire `sentinel-custody-1` receipt, including both case and evidence IDs, source, size, SHA-256, SHA-512, custodian, chain entries, chain head and receipt checksum. File name, case notes, membership, trust configuration and acquisition history outside that receipt are excluded. No packet-supplied key establishes trust. See [implementation](../backend/seal.py) and [tampering tests](../tests/test_signatures.py).

Repeat `--trust` only for approved public keys. During rotation verify the replacement through an independent channel, add it, re-sign current material, and remove old keys from the allowlist when approval ends. For compromise remove the key immediately from every verifier, retain a separate record of the decision and reassess earlier signatures. Removal withdraws current trust even for old signatures. The service does not infer a signing date. A previously signed original and old receipt can still verify offline without a separately maintained latest checkpoint. A replaced trust store or rolled-back database requires an independent comparison. There is no trusted timestamp, origin certification or independent forensic attestation.

## خطوات عربية

نزّل الإيصال بعد آخر تحقّق، وراجع المصدر والمعرّفات. أنشئ المفتاح على جهاز توقيع منفصل بالأمر الأول أعلاه، ثم وقّع الإيصال مع الأصل. احفظ المفتاح الخاص المشفّر وعبارة مروره بعيدًا عن التطبيق. سلّم المدقّق المفتاح العام عبر قناة موثوقة مستقلة. احتفظ بآخر بصمة إيصال لكل دليل خارج المنصة. شغّل أداة التحقّق مع خيار `--latest` إذا أردت كشف إيصال قديم سليم التوقيع. يحتاج التطبيق إلى مجلد مفاتيح عامة فقط عند إرفاق الحزمة. عند سحب الثقة احذف المفتاح العام من قائمة الثقة المعتمدة لدى المدقّقين، وأعد تقييم التوقيعات السابقة. لا يمنح التوقيع وقتًا معتمدًا أو شهادة جنائية.

## Rotation and revocation in 1.1

Have a custodian verify each replacement public fingerprint separately. Distribute just the replacement public PEM and record the change in the independent ledger. Re-sign a fresh receipt under the new key after checking the original. Keep superseded packets for history. For a revoked key, remove its public PEM from the server trust directory and set SENTINEL_REVOKED_KEYS to its 64-character lowercase key ID. Supply multiple IDs as a comma-separated list, and restart. A revoked fingerprint takes precedence even if the PEM returns. Invalid lists fail verification. This is an operator-managed policy, with no automated authority, trusted clock or private-key recovery.

The offline verifier also accepts repeated `--revoke KEY_ID` options. Add `--require-latest --latest CHECKSUM` to require a separately recorded current receipt. Refresh the ledger after every change. A valid signature alone cannot tell whether the operator was given an older valid packet.
