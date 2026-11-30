# Idempotent publishing

A publisher sends an event, the connection drops before the confirm arrives. Was it written? You do not know, so you send it again. With GuaraMQ, resending is safe: give the event an `x-message-id` and a retry is recognized and confirmed without writing twice. Even after a restart, a `SIGKILL` or a failover.

```python
import uuid

msg_id = str(uuid.uuid4())   # generate once, reuse on every retry
ch.basic_publish("orders", "order.paid", body,
    pika.BasicProperties(message_id=msg_id, headers={"x-aggregate-id": "order-42"}))
```

The AMQP `message_id` property works, and so does the `x-message-id` header.

## How a retry is recognized

| Retry | How | For how long |
|---|---|---|
| With `x-expected-version` | The aggregate's event at version `expected + 1` has the same message id | The whole log |
| Without `x-expected-version` | A persistent index of message ids | `x-idempotency-window-ms` (default 1 hour) |

With `x-expected-version` it is the most robust: the version check itself tells the retry apart from a real conflict, forever. A different message id with the same stale version is still a conflict.

## The window

The message id index is cleaned by time, so its size follows throughput × window, not the size of the log. Set the window per exchange:

```python
ch.exchange_declare("orders", "direct", durable=True,
                    arguments={"x-idempotency-window-ms": 24 * 3600 * 1000})
```

`0` turns it off. In front of the index there is an in-memory cache per exchange (`--idempotency-cache-capacity`, 100000 ids by default).

!!! note
    On the PostgreSQL connector, reusing a message id on the same aggregate after the window is a conflict (a `UNIQUE` constraint), not a new event.

Next: [exchange types and routing](routing.html).
