# Reading a static observation

Use the built-in **marker.txt** in the synthetic lab. File analysis retains descriptive records. To preserve a verified copy, follow the separate [evidence procedure](DIGITAL-FORENSICS.md). Do not submit suspected live material to a public issue.

- The analyzer accepts a nonempty authorized sample up to 8 MiB. It compares signatures, reports SHA-256 and SHA-512, and provides MD5 and SHA-1 for comparison with old records. Keep a strong digest with the reference.
- A PE identification requires the expected header in range. The analyzer checks the section table for 1–96 entries and reports sizes, whether recorded ranges fit and selected flags. ELF reports word size and machine. Recognized little-endian Mach-O headers report word size, CPU, subtype, file type and command count. These are partial structural descriptions.
- The entropy score measures byte distribution. The peak over complete 4096-byte blocks can differ from the whole file. Compression and encryption can produce high values. A small allowlist of tokens in an initial prefix protects against printing arbitrary contents.
- An isolated YARA process accepts a restricted grammar. A marker match shows that the marker was present. A failure, unsupported syntax or no match cannot establish safety. The analyzer never executes the file or expands an archive. Preserve the original and inspect ambiguous results in your approved review process.

See [implementation](../backend/analysis.py), [worker](../backend/yara_worker.py), [benign cases](../tests/test_analysis.py) and [compatibility fixtures](../benchmarks/ultimate/rules.json).
