# Kubernetes

The repository has example manifests in [`deploy/kubernetes`](https://github.com/VictorCarlquist/GuaraMQ/tree/main/deploy/kubernetes):

| File | What |
|---|---|
| `guaramq-single-node.yaml` | One broker with a persistent volume |
| `guaramq-postgres-ha.yaml` | N stateless brokers over PostgreSQL HA (lease mode) |
| `consumer-deployment.yaml` | A consumer deployment |
| `keda-scaledobject.yaml` | Autoscaling consumers by active aggregates |

Credentials come from a Kubernetes `Secret` (named `guaramq` in the examples), never from the manifest itself.

## Things to get right

- **File descriptors**: each exchange keeps segment files open. Raise `RLIMIT_NOFILE` in the runtime.
- **Graceful shutdown**: on `SIGTERM` the broker stops cleanly. Everything confirmed is already on disk, so a kill is safe too, just slower to recover.
- **Exit code 75**: in cluster modes a node that loses leadership in a way it cannot recover from, or that needs a resync, exits with 75 on purpose. Let Kubernetes restart it (`restartPolicy: Always`).
- **Probes**: `GET /health` on the admin port, no login needed.
- **Scale consumers on active aggregates**: see [Monitoring and autoscaling](monitoring.html).

The image keeps data in `/data`. In Raft mode, use a StatefulSet so each node keeps its identity and its volume.
