# Transactions

The classic problem: you consume an event, do some work, publish the result and ack the input. Crash between the publish and the ack, and the input comes back: the result is published twice. Crash before the publish, and you need the input to come back. AMQP transactions solve it: the publishes and the acks of a channel are applied together, on `tx.commit`.

```python
ch.tx_select()
for method, props, body in ch.consume("orders.in", inactivity_timeout=1):
    if method is None:
        break
    ch.basic_publish("invoices", "created", make_invoice(body),
                     pika.BasicProperties(headers={"x-aggregate-id": props.headers["x-aggregate-id"]}))
    ch.basic_ack(method.delivery_tag)
    ch.tx_commit()          # or ch.tx_rollback(): nothing published, the input stays pending
```

Consume → process → publish, **exactly once**.

## What commit does

1. Checks that every acked delivery is still yours (its lock has not expired).
2. Gives each publish a message id, if it has none.
3. Writes an *intent* (the publishes plus the identity of the acked deliveries) to an internal log, `amq.gmq.tx`.
4. Applies the publishes and waits for them to be durable.
5. Only then applies the acks.
6. Marks the intent as done.

## If something breaks

| What happens | Result |
|---|---|
| Crash before step 3 | Nothing happened: the input is delivered again, nothing was published |
| Crash after step 3 | The next start (or the next Raft leader) finishes the commit before accepting clients. Publishes are deduplicated, acks are idempotent |
| A publish is refused (e.g. a version conflict) | Acks are not applied: the input comes back. Never loss, at worst at-least-once |
| The input's lock expired (`x-ack-timeout-ms`) | The commit fails (the channel closes with 406) and nothing is published |
| `tx_rollback()` | Buffered publishes are dropped, acked deliveries are unacked again |

## Rules

- `tx.select` and `confirm.select` cannot be used on the same channel (as in AMQP).
- Nacks and rejects inside a transaction are applied after the commit.
- In [Multi-Raft](multi-raft.html), every exchange and queue of a transaction must be in the same group (same hash tag).
- Visibility is per exchange: another consumer may see the first publish of a commit a moment before the second one.

Next: [AMQP 0-9-1 (Pika)](amqp091.html).
