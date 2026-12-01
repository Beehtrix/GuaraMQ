# Python consumer middleware

The repository ships a small consumer wrapper, `clients/python/guaramq_consumer.py`, for the common case: a consumer that updates a projection in a SQL database. It takes care of the boring and dangerous parts so your handler only does business logic.

## What it guarantees

Inside your projection's own SQL transaction:

1. **Idempotency**: `(queue, aggregate_id, event_version)` is recorded in `processed_events`; a duplicate is acked and skipped.
2. **Monotonic versions and fencing**: an event older than the last one processed, or with an older `x-lock-epoch`, is rejected as stale (a zombie delivery).
3. **Ack only after commit**: the ack goes out only after your transaction commits.
4. **Graceful shutdown**: on `SIGTERM` it cancels the consumer, drains what is in flight and closes cleanly (good for Kubernetes).

## Using it

```python
import sqlite3
import pika
from guaramq_consumer import GuaraConsumer

db = sqlite3.connect("projection.db")
db.execute("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, status TEXT)")
conn = pika.BlockingConnection(pika.ConnectionParameters("localhost"))

def handler(cursor, aggregate_id, version, props, body):
    # Runs inside the same transaction as the idempotency bookkeeping.
    cursor.execute("INSERT OR REPLACE INTO orders(id, status) VALUES (?, ?)",
                   (aggregate_id, body.decode()))

GuaraConsumer(conn.channel(), "billing", db, handler, prefetch=10).run()
```

The handler gets the cursor of the open transaction, the aggregate, the version, the AMQP properties and the body. For events without an aggregate (lock-free lane), `aggregate_id` and `version` are `None`. If the handler raises, the transaction is rolled back and the event is nacked with requeue.

The wrapper drives the connection itself (`process_data_events`), so it takes a channel of a `pika.BlockingConnection`. Pika 1.5 deprecates that class and it still works until Pika 2.0; the wrapper will move to `pika.Connection` before then.

It works with any DB-API 2.0 connection. For psycopg, pass `paramstyle="%s"`. For fanout consumers that must see every version without gaps, pass `contiguous=True`. The file is short and meant to be read and adapted.

Next: [configuration](configuration.html).
