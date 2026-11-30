# Backup and restore

Backups are logical and incremental, and they go through the same storage interfaces as everything else. So they work with every backend, and you can restore into a different one (back up `fs_log`, restore into `embedded_kv`).

## With the broker running

Start the broker with `--backup-dir /backups`, then:

```bash
curl -u admin:... -X POST localhost:8080/admin/backup \
     -H 'content-type: application/json' -d '{"name": "nightly"}'
curl -u admin:... localhost:8080/admin/backups
```

Run it again with the same name and only what changed is exported.

## Offline

With the broker stopped, using the same storage options as the broker:

```bash
guaramq backup  --to /backups/nightly --data-dir ./data
guaramq restore --from /backups/nightly --data-dir ./data-new                          # everything
guaramq restore --from /backups/nightly --data-dir ./data-new --until-ms 1764430000000  # point in time
```

## A new cluster from a backup

```bash
guaramq --storage-backend raft ... --restore-from /backups/nightly
```

The first leader restores through Raft, so every replica gets the data. In Multi-Raft there is one directory per group (`group-<g>`), and the new cluster must have the same number of groups.

## How it works

- **Incremental**: logs are append-only, so each run exports only the offsets after the previous backup. If an exchange was recreated, or retention deleted past the end of the backup, that exchange is exported again from scratch. A backup can keep more history than the live log.
- **Consistent and crash safe**: queue states are read before the log heads, so no queue points past the exported events. New files carry a generation number, every chunk has a CRC, and `manifest.json` is replaced atomically at the end. An interrupted backup leaves the previous one intact.
- **Point in time**: each log goes back to its last event with `timestamp <= until`. Queue positions, retries, DLQ pointers and bindings are adjusted so nothing points to an offset that no longer exists.
- **Versions are kept**: aggregate versions from before the backup's first offset are saved, so a restored log never reuses a version.
- **Safe target**: restore only runs into an empty target. Interrupted? Run it again and it continues where it stopped.

!!! note
    Aggregate snapshots (`PUT .../snapshot`) are a cache rebuilt from events, so they are not in the backup.
