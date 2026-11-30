# Membership and resync

Nodes come and go. In Raft modes you can add and remove them at runtime, and a replica that loses data repairs itself.

## Adding a node

Start the new node with `--raft-peers` listing itself and the others, then tell the cluster:

```bash
curl -X POST localhost:8080/admin/cluster/members -H 'content-type: application/json' \
     -d '{"node_id": 4, "raft": "10.0.0.4:7000", "amqp": "10.0.0.4:5672", "admin": "10.0.0.4:8080", "grpc": "10.0.0.4:9090"}'
curl localhost:8080/admin/cluster/members        # leader, voters, learners, operations in progress
```

The node joins as a *learner* (it does not count for the quorum yet), catches up through a snapshot, and is promoted to voter. The call answers `202` right away; follow the progress with `GET`.

## Removing a node

```bash
curl -X DELETE localhost:8080/admin/cluster/members/2
```

Refused (`409`) if the remaining voters would not have a live majority. You cannot remove your way into a cluster that stops writing.

## Automatic resync

Each node checks its own replica every `--raft-resync-check-ms` (10 s). If a segment is missing:

1. the node asks the leader to remove it;
2. it writes a `RESYNC` marker and stops (exit 75, the supervisor restarts it);
3. on restart it wipes its copy of the data and asks to join again as a learner;
4. it gets a snapshot from the others and is promoted.

Why not just wipe and restart? A voter that forgets its data also forgets its vote and the entries it acknowledged; if it kept voting, committed data could be lost. Leaving first makes it safe.

You can also trigger it by hand:

```bash
curl -X POST localhost:8080/admin/cluster/members/3/resync
```

Or create an empty `RESYNC` file in the node's data directory before restarting it.

## Multi-Raft

The same, per group, on any node:

```bash
curl localhost:8080/admin/groups/0/members
curl -X POST localhost:8080/admin/groups/0/members -d '{"node_id": 3, "raft": "...", ...}'
curl -X DELETE localhost:8080/admin/groups/0/members/3
curl -X POST localhost:8080/admin/groups/0/members/3/resync
```

That is how you grow or shrink a group created with `--raft-replicas`.

!!! note
    In Multi-Raft a resync restarts the whole node; its other groups just catch up from their logs.
