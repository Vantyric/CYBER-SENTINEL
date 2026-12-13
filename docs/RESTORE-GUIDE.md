# Restore the project or an investigation workspace

[Arabic Mac operator steps](MAC.ar.md) cover installation, start, stop, isolated upgrade and rollback. A ZIP or Git bundle restores code. Separately preserve the paired database and evidence, original files, operator settings, encrypted private keys, public allowlist and latest independent receipt digests. Storage snapshots omit key material, sessions, nested recovery points and any private files outside the defined inventory.

For the tested 3a44299 → 1.0.0 SQLite path, stop the prior version after jobs finish. Make and verify a prior-version backup. Install the new source separately. From the new checkout run `bash scripts/mac.sh upgrade /private/path/to/snapshot /private/path/to/new-workspace` with absolute paths. This specific 003 → 003 combination was tested. Set SENTINEL_DATA to the new directory. Check audit continuity, accounts, report access, case links, hashes and optional course upgrade before switching. To roll back use the preserved original or restore the prior snapshot under the prior code in another new folder. New access controls are not enforced by older clients. Never point an older service at an upgraded workspace.

For SQLite 1.0.0 to 1.0.1, stop the old instance after all jobs settle and make a fresh snapshot. Restore with 1.0.1 into a new directory. Both versions use schema 003. Check audit validity, case membership, evidence digests and report links before selecting the new directory. Keep the original for rollback.

## Recover the source

Choose the required release and download its bundle and matching checksum list from the [release page](https://github.com/Vantyric/CYBER-SENTINEL/releases). Keep other files named in the list beside it. Confirm the release owner, tag and commit separately. Checksums only have value when their origin is trusted.

```sh
shasum -a 256 -c "$CHECKSUM_FILE"
git clone "$BUNDLE_FILE" restored-sentinel
cd restored-sentinel
git fsck --full
git rev-parse HEAD
git tag --list
```

Set the two variables to the downloaded filenames before running the commands. Compare HEAD, or the desired tag's commit, with the release receipt. Follow the [quick start](../README.md). The source archive contains training fixtures and code. It contains no live database, account secrets or private evidence. Keep operational backups separate.

## Before either data recovery path

* Stop application processes, importers and external writers. Confirm the configured database and the corresponding evidence directory. Use a private storage location outside Git and a protected OS account.
* Archive only data you are authorized to handle. Backups contain account hashes, notes, raw-event fields and copies of evidence. Encrypt storage and restrict access. The application omits active sessions from both formats.
* Preserve a separate trusted copy of the manifest digest. Compare it with the output of `shasum -a 256 ../snapshot/manifest.json` before recovery. Do not restore an untrusted archive. Checksums and local chains cannot stop someone with access to both the backup and its reference from modifying them together.
* Use a new destination. The operations create the destination directory themselves. They refuse a directory that already exists. The snapshot and restore paths require an existing parent directory. A handled failure removes the newly created partial directory. Preserve the original database and vault until all checks succeed.
* Restore using the same release and schema revision first. Upgrade only after verifying the recovered data.

### Finish pending background imports before a snapshot

RC3 adds [saved local import jobs](RELIABLE-IMPORTS.md). Both SQLite and PostgreSQL snapshot and restore paths reject background attempts in `queued`, `running` or `cancelling` states. The application snapshot does not include `SENTINEL_DATA/pending-imports`, whose original uploaded bytes are required for an interrupted job's full replay. Terminal attempt history remains part of the database snapshot.

Before stopping the service, check **Settings → Import history**, let each pending job finish or request cancellation, and confirm a terminal result. Then stop the service and run the backup. Stopping during an active import can leave a recoverable queued job; a graceful stop alone does not make the workspace eligible for a snapshot. Reopen the original workspace, let that job finish or cancel it, confirm the result, and stop again.

Do not remove saved inputs or edit attempt states to make the guard pass. Startup checks saved input SHA-256 and respects durable cancellation markers; a valid interrupted input is replayed from the beginning within the restart limit. Saved queue bytes are private but not encrypted by the application. Keep the original data directory and its configured database together while resolving an interrupted job. Follow the same-release rule above rather than using an older backup command to omit a newer release's pending data.

## SQLite and evidence

Use the default SQLite file within the original SENTINEL_DATA directory. Leave DATABASE_URL unset. The offline operator commands copy the database through SQLite's backup interface, remove sessions, finalize the private journal, check foreign keys, and verify that the receipt inventory agrees with the actual evidence bytes. A missing blob, symlink or mismatched digest aborts the operation.

```sh
uv run cyber-sentinel backup ../snapshot
shasum -a 256 ../snapshot/manifest.json
uv run cyber-sentinel restore ../snapshot ../recovered
SENTINEL_DATA=../recovered uv run cyber-sentinel status
SENTINEL_DATA=../recovered uv run cyber-sentinel serve
```

After recovery, log in again and compare evidence digests to the independent intake records. The [regression tests](../tests/test_recovery_pro.py) simulate a missing manifest entry, an altered original, a retained session and a symlink.

## PostgreSQL and evidence

Use a dedicated PostgreSQL database with the application in schema public. The operator supplies database credentials through a private environment or password file. Do not paste credentials into command history. The account must be able to read all source tables. For the new database it needs migration, table lock, insert and sequence management privileges. Both connections must use the SQLAlchemy `postgresql+psycopg` driver. The current supported recovery path uses the same schema and PostgreSQL major version.

1. Set DATABASE_URL to the stopped source and SENTINEL_DATA to its existing vault. Run the snapshot command. Store the returned manifest digest independently.

   ```sh
   uv run cyber-sentinel pg-backup ../snapshot
   ```

2. Provision an empty database, for example `sentinel_recovered`. Set DATABASE_URL to that database using the secure mechanism chosen above. Keep SENTINEL_DATA pointed at a separate scratch location during the restore. Importing the application creates SENTINEL_DATA automatically. The new destination vault must remain absent until the restore command creates it.
3. Verify the manifest digest, then run the following commands. The explicit database name must match the destination URL exactly.

   ```sh
   shasum -a 256 ../snapshot/manifest.json
   uv run cyber-sentinel pg-restore ../snapshot ../recovered-vault --database sentinel_recovered
   SENTINEL_DATA=../recovered-vault uv run cyber-sentinel status
   ```

4. Compare returned table and blob counts with the source, require audit_valid to be true, and open the restored workspace on loopback. Check user permissions, known event and alert links, and each evidence receipt. Verify that the previous session cannot be reused. Keep the matched new DATABASE_URL and SENTINEL_DATA together for all subsequent commands.
5. On failure, keep the source offline while investigating. Migrations can leave a schema in a new database. The data transaction rolls back on a handled COPY or evidence failure. Use a separate new database and vault for a retry. A process crash or ambiguous commit may leave partial filesystem state. A database transaction and a directory do not provide an atomic cross-device commit.

### What this mechanism preserves

[pg_backup.py](../backend/pg_backup.py) opens a read-only [repeatable-read transaction](https://www.postgresql.org/docs/17/transaction-iso.html). It selects application tables from SQLAlchemy metadata, orders rows by primary key and streams [COPY text](https://www.postgresql.org/docs/17/sql-copy.html) through the driver. It separately reads each referenced vault copy and compares its SHA-256 with the recorded receipt. Uploaded filenames never select backup paths.

The restore validates table membership and migration revision, locks the destination tables and requires them to be empty. It inserts rows in dependency order, checks the input digests, re-exports every restored projection to verify row counts and byte identity, and uses [transactional sequence restart](https://www.postgresql.org/docs/17/sql-altersequence.html) above the largest present ID. Foreign keys remain enabled. It checks the evidence inventory and audit chain before committing.

Application users and roles are copied. PostgreSQL server users, grants, replication configuration, external objects and original sequence gaps need separate administration. This is an application snapshot, with no point-in-time recovery or legal certification claim.

### Reproduce the isolated drill

```sh
uv run python -m scripts.postgres_recovery --postgres-bin /path/to/trusted/postgresql/bin
```

Run as a non-root user with a compatible local installation containing initdb, pg_ctl and postgres. The script creates a temporary SCRAM-protected cluster bound only to 127.0.0.1 and two random test databases. CI can instead supply SENTINEL_TEST_PORT and SENTINEL_TEST_PASSWORD for its dedicated temporary service and omit the directory. Keep that mode restricted to the disposable service. No configured application DATABASE_URL is used.

The drill rejects an altered source, corrupts a copy after a valid backup, checks that a failed restore leaves no application rows or new vault, restores the intact archive, and refuses a second import into the populated database. It verifies the audit chain, sessions, case relations, subsequent ID allocation and evidence access as both Viewer and Administrator. See [the test script](../scripts/postgres_recovery.py).

The RC3 drill also checks the three pending states with real PostgreSQL COPY projections and matching hashes. Each rejected restore must leave an empty database and no vault. Completed attempt history survives. Missing or invalid background status metadata fails closed. [Native drill output](../benchmarks/rc3/recovery.json).

## 1.1 restoration from GitHub

Follow the [independent installer](DEPLOYMENT-GUIDE.md) to retrieve a named ZIP, bundle or Git tag. The recovery bundle contains source history and version references. Choose main explicitly with `git clone -b main CYBER-SENTINEL-ULTIMATE-SOURCE.bundle restored-sentinel` and check `git fsck --full`. After cloning a bundle, set origin back to https://github.com/Vantyric/CYBER-SENTINEL.git before fetching future changes.

The verified 1.0.1 → 1.1 SQLite path restores a stopped, paired snapshot into a new directory. Both use schema 003. Keep protected originals and operator-selected keys separately. The optional launcher marker is outside the data snapshot by design. Start a restored directory using the CLI with SENTINEL_DATA set, never by initializing a new account on top of it. Check evidence counts and the audit trail. Reinstall the previous source and use untouched original data for rollback. No previous account is needed for an independent clean installation.
