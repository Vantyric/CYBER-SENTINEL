# Restoration

## Project source

Verify the SHA-256 file beside the bundle and archive. The checksum file is useful only if its origin is trusted.

```sh
shasum -a 256 -c CYBER-SENTINEL-V1.0-SHA256SUMS.txt
git clone CYBER-SENTINEL-V1.0-SOURCE.bundle restored-sentinel
cd restored-sentinel
git fsck --full
git rev-parse HEAD
git tag --list
```

Compare the hash to the release receipt, then follow [the quick start](../README.md). An online alternative is a clone of the published repository. The archive holds tracked source and project materials. None of these artifacts contain operator passwords, a live database or evidence bytes. Training data is reproducible from code.

## Private SQLite data

Stop the server. In the original configured workspace create a snapshot to a new private directory outside the checkout. Restore a trusted snapshot into another new directory.

```sh
uv run cyber-sentinel backup ../snapshot
uv run cyber-sentinel restore ../snapshot ../recovered
SENTINEL_DATA=../recovered uv run cyber-sentinel status
SENTINEL_DATA=../recovered uv run cyber-sentinel serve
```

The snapshot contains account hashes and evidence. Restrict permissions and encrypt backup storage. Session rows are removed. Existing destinations fail closed. Verify audit continuity and recheck every evidence copy with the original receipt. A rewritten unsigned manifest cannot establish provenance. Snapshot and restore commands support the default SQLite layout only.

For PostgreSQL stop writers and separately preserve a consistent pg_dump plus the matching vault volume. Restore into an empty isolated database with the same compatible server and migration version. Validate counts and evidence before switching workspaces. PostgreSQL disaster recovery was not tested in this release.
