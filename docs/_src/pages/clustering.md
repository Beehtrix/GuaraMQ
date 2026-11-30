# Clustering overview

One node is great until it is not. GuaraMQ has three ways to run as a cluster, and in all of them a write is confirmed only after it is durable on the replicated side.

| Mode | Replication | Leader election | Typical use |
|---|---|---|---|
| Single node (`fs_log`, `embedded_kv`, `hybrid`) | None (local fsync) | — | Dev, edge, a single host |
| PostgreSQL lease (`--storage-backend postgres`) | Your PostgreSQL HA | A lease with a fencing epoch | Teams already running PostgreSQL HA |
| [Raft](raft.html) (`--storage-backend raft`) | Raft over local storage | Pre-Vote, randomized timeouts | 3 to 5 nodes, no external database |
| [Multi-Raft](multi-raft.html) (`--raft-groups N`) | N Raft groups on one port | Per group, leaders balanced | 3 to 5 nodes, writes spread across nodes |

## Things that are the same everywhere

- **One leader runs the actors.** In each group, the leader owns the exchanges and queues. The other nodes forward clients to it, so you can connect to any node.
- **Writes are confirmed after replication.** A confirm means committed by PostgreSQL or by the Raft quorum.
- **Zombie leaders cannot write.** A node that cannot prove it is the leader is fenced: it stops serving and refuses every write. Deliveries carry `x-lock-epoch`, derived from the leader term, so acks from an old leader's consumers are ignored.
- **Consumers follow the leader.** When leadership moves, consumers are cancelled on the old leader and resubscribe on the new one.

## PostgreSQL lease mode

```bash
guaramq --storage-backend postgres --postgres-url postgres://... \
        --node-id broker-1 --advertise-amqp 10.0.0.1:5672 --advertise-admin 10.0.0.1:8080
```

N stateless brokers share one PostgreSQL. One holds the lease and runs the actors; the others proxy to it and take over when the lease expires (`--lease-ttl-ms`, 10 s). Replication and durability are PostgreSQL's job.

## Which one?

- Already have PostgreSQL HA you trust? Lease mode is the least moving parts.
- Want no external dependency? [Raft](raft.html).
- One Raft leader is your bottleneck? [Multi-Raft](multi-raft.html) spreads leaders across nodes.
