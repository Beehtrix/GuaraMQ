# Streams and consumer groups

Queues are great for work: each event processed once, retries, DLQ. Sometimes you want something else: read the whole history, or several independent readers, each at its own pace, like Kafka. For that, consume the exchange log directly.

```python
ch.basic_qos(prefetch_count=100)
ch.basic_consume("orders", on_message, arguments={
    "x-consumer-group": "billing",   # position kept by the server
    "x-stream-offset": "first",      # where a new group starts
})
```

Note the first argument: it is the **exchange name**, not a queue. `x-stream-offset` and/or `x-consumer-group` is what tells GuaraMQ to read the log.

## Where to start

`x-stream-offset` accepts:

| Value | Starts at |
|---|---|
| `"first"` | The oldest event still in the log |
| `"last"` | The newest event |
| `"next"` (default) | Only what is published from now on |
| an offset, e.g. `1200` | That offset |
| an AMQP timestamp | The first event at or after that time |

Each delivery carries `x-global-offset`, so you always know where you are.

## Consumer groups

With `x-consumer-group`, the server remembers the position of the group: the first offset not yet acked. Disconnect, restart the broker, come back next week: the group continues where it stopped, and `x-stream-offset` is only used the very first time.

- Positions are saved every 100 ms, on rebalance and when a member leaves. After a crash, at most the last 100 ms of acks are delivered again.
- In Raft modes, positions are replicated like everything else.
- Different groups are independent: `billing` and `audit` read the same exchange at their own pace.

## Partitions and members

Several consumers with the same group split the exchange's [partitions](partitions.html) among themselves. A member joins or leaves, the partitions are rebalanced, and a partition that moves restarts from the group's position (unacked events are delivered again: at-least-once).

A plain exchange has one partition, so one member reads and the others wait as standby.

## Acks and nacks

| You do | Effect |
|---|---|
| `basic.ack` | Moves the group's position forward |
| `basic.nack(requeue=True)` | Delivers that event again |
| `basic.nack(requeue=False)` / `basic.reject` | Skips it (counts as processed) |
| `no_ack=True` | Commits on send |

`basic.cancel` stops new deliveries, but acks of events already in flight still count.

## Managing groups

```bash
curl localhost:8080/admin/consumer-groups                       # members, owners, position, lag
curl -X PUT localhost:8080/admin/consumer-groups/billing/offsets \
     -H 'content-type: application/json' -d '{"exchange": "orders", "offset": "first"}'
curl -X DELETE "localhost:8080/admin/consumer-groups/billing?exchange=orders"   # only without members
```

The offset can be `"first"`, `"last"`, `"next"`, a number or `{"timestamp_ms": T}`, and you can pass `"partition": n` to move only one. Moving a group with active members works: they restart from the new position.

The [web console](console.html) has a *Consumer groups* page with lag per partition and buttons for all of this.

Next: [transactions](transactions.html).
