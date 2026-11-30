# Admin HTTP API

Everything the [web console](console.html) does goes through this API, on the admin port (8080). With `--users-file` it needs HTTP Basic login: `monitoring` users can call `GET`, `administrator` users can call everything (see [Security](security.html)). Requests and answers are JSON.

```bash
curl -u admin:secret localhost:8080/admin/overview
```

## Health and metrics

| Route | What |
|---|---|
| `GET /health` | `ok` (no login) |
| `GET /metrics` | Prometheus ([Monitoring](monitoring.html)) |
| `GET /keda/queues/{queue}` | Queue metrics for KEDA (`active_aggregates`, `in_flight`, ...) |
| `GET /api/queues/{vhost}/{queue}` | RabbitMQ API subset for KEDA's `rabbitmq` scaler |

## Topology and stats

| Route | What |
|---|---|
| `GET /admin/overview` | Exchanges, queues and their metrics |
| `GET /admin/topology` | Exchanges, queues and bindings |
| `GET /admin/queues` | Metrics of every queue |
| `GET /admin/stats/overview`, `/admin/stats/latest` | Time series and latest rates (last 10 minutes) |
| `GET /admin/stats/queues/{q}`, `/admin/stats/exchanges/{x}` | Time series of one queue or exchange |

## Exchanges and events

| Route | What |
|---|---|
| `GET /admin/exchanges/{x}/events` | Browse the log: `from`, `before`, `at_ms`, `aggregate`, `q` (text search), `partition`, `limit` |
| `GET /admin/exchanges/{x}/events/{offset}` | One event with headers and payload |
| `GET /admin/exchanges/{x}/aggregates/{id}` | Rebuild an aggregate: latest snapshot plus the events after it (`from_version`, `limit`) |
| `PUT /admin/exchanges/{x}/aggregates/{id}/snapshot` | `{"version": n, "content_type": "...", "payload": ...}` |
| `PATCH /admin/exchanges/{x}/config` | Change codec, segment size or retention at runtime |
| `GET /admin/exchanges/{x}/storage` | Log integrity: state and lost ranges |
| `POST /admin/exchanges/{x}/storage/accept-loss` | Acknowledge lost ranges ([Log integrity](integrity.html)) |

## Queues

| Route | What |
|---|---|
| `GET /admin/queues/{q}/inspect` | Snapshot: sub-queues, in-flight deliveries, consumers, DLQ (nothing is consumed) |
| `GET /admin/queues/{q}/pending` | Pending events in delivery order (`aggregate`, `skip`, `limit`) |
| `POST /admin/queues/{q}/purge` | Drop pending events |
| `POST /admin/queues/{q}/redrive` | Redrive the DLQ; optional `{"aggregate_id": "..."}` |

## Consumer groups

| Route | What |
|---|---|
| `GET /admin/consumer-groups` | Groups, members, partition owners, positions and lag |
| `PUT /admin/consumer-groups/{g}/offsets` | `{"exchange": "...", "partition": n?, "offset": "first" \| "last" \| "next" \| N \| {"timestamp_ms": T}}` |
| `DELETE /admin/consumer-groups/{g}?exchange=X` | Forget a group without members |

## Backups

| Route | What |
|---|---|
| `POST /admin/backup` | Incremental backup into `--backup-dir/<name>` (body `{"name": "..."}`, default `default`) |
| `GET /admin/backups` | Backups and their contents |

## Cluster

| Route | What |
|---|---|
| `GET /admin/cluster` | Leader and epoch; in Multi-Raft, every group with leader, term, indexes and replicas |
| `GET /admin/cluster/members` | Raft membership: leader, voters, learners, operations in progress |
| `POST /admin/cluster/members` | Add a node: `{"node_id", "raft", "amqp", "admin", "grpc"}` (answers 202) |
| `DELETE /admin/cluster/members/{id}` | Remove a node (refused without a live majority) |
| `POST /admin/cluster/members/{id}/resync` | Resync a node's replica |
| `GET`, `POST /admin/groups/{g}/members`, `DELETE`, `POST .../{id}/resync` | The same per group, in Multi-Raft |
| `GET /admin/placement/{name}` | Multi-Raft: hash tag, group and leader of a name |
| `POST /admin/groups/{g}/transfer-leader/{node}` | Multi-Raft: move a group's leader |
