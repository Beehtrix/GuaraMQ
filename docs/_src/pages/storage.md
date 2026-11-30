# Storage backends

Logs, queue state and topology live behind a small set of storage interfaces, with several implementations. Pick one for the whole broker with `--storage-backend`, and override it per exchange with `x-storage-backend` if you like.

| Mode | Logs | Queue state and topology | Good for |
|---|---|---|---|
| `fs_log` (default) | Segment files | Local WAL files | Most cases: fast, simple, S3 tiering |
| `embedded_kv` | Embedded key-value store | Same store | Many small exchanges, one file to back up |
| `hybrid` | Segment files | Embedded key-value store | Big logs with lots of queue churn |
| `postgres` | PostgreSQL | PostgreSQL | Teams already running PostgreSQL HA (see [Clustering](clustering.html)) |
| `raft` | Local, replicated by Raft | Local, replicated by Raft | 3 to 5 nodes, no external database (see [Raft](raft.html)) |

## fs_log

Each exchange gets a directory of segment files (64 MiB by default, `x-segment-max-bytes`). Writes are batched with CRC32 checksums and an offset index, and every closed segment gets a small summary file used at boot and for [integrity checks](integrity.html).

- **Compression**: `x-compression-codec` (`none`, `lz4`, `zstd`) for new batches; tiny batches skip compression automatically (`x-compression-min-batch-bytes`). `x-cold-compression-codec` recompresses closed segments in the background.
- **S3 tiering**: with `--s3-endpoint` and friends, closed segments go to S3 (checksum verified) and only the newest `--tiering-keep-local-segments` stay on local disk. Reads of old segments come back from S3 transparently.
- **Crash safety**: a torn write at the end of the active segment is truncated at boot; nothing confirmed is lost.

## Mixing backends

In single-node mode, each exchange can choose its own backend:

```python
ch.exchange_declare("audit", "direct", durable=True, arguments={"x-storage-backend": "postgres"})
```

`postgres` per exchange needs `--postgres-url`.

## Disk full

When disk usage passes `--disk-circuit-breaker-pct` (85%), publishes are refused until there is room again. Better a clear error than a corrupted log ;)
