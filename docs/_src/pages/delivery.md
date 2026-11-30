# Delivery and acknowledgements

GuaraMQ is **at-least-once**. An event can be delivered again after a consumer crash, a lost ack, a lock timeout or a leader change. That is normal, and the broker tells you when it happens.

## Acks, nacks and timeouts

| You do | The broker does |
|---|---|
| `basic.ack` | Moves the aggregate forward; the next event of it can be delivered |
| `basic.nack(requeue=True)` | Delivers the event again (counts as a retry) |
| `basic.nack(requeue=False)` / `basic.reject` | Sends the event to the dead letters right away |
| Nothing for `x-ack-timeout-ms` | Takes the event back and delivers it again (counts as a retry) |
| Channel or connection closes | Unacked events go back right away |

After `x-max-retries` deliveries the event is dead-lettered (see [Dead letters and redrive](dead-letters.html)).

## Headers on every delivery

| Header | What it is |
|---|---|
| `x-aggregate-id` | The aggregate |
| `x-event-version` | The event's version inside the aggregate |
| `x-global-offset` | The event's position in the exchange log |
| `x-lock-epoch` | Fencing token of this delivery (see below) |

A delivery that is a retry comes with the AMQP `redelivered` flag set.

## Zombie consumers and `x-lock-epoch`

Picture this: a consumer freezes for a long GC pause, its lock times out, the event goes to another consumer, and then the first one wakes up and acks. Who wins?

Each delivery carries a fencing token, `x-lock-epoch = (leader_epoch << 32) | sequence`. An ack with a stale token is ignored, so a zombie consumer cannot settle work it no longer owns. If your consumer writes to a database, store the token with your progress and reject writes with an older one. The [Python consumer middleware](consumer-middleware.html) does exactly that.

## Deduplicating on the consumer side

Because ordering is per aggregate, deduplication is cheap: keep the last processed version of each aggregate and ignore anything with a version less than or equal to it.

```python
last = db.last_version(props.headers["x-aggregate-id"])
if props.headers["x-event-version"] <= last:
    ch.basic_ack(method.delivery_tag)   # already done, just ack
    return
```

!!! tip
    If you need the output of processing to be published exactly once (consume → process → publish), use [transactions](transactions.html) instead of deduplicating downstream.

Next: [dead letters and redrive](dead-letters.html).
