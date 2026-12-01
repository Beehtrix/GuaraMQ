# Tutorial: your first app

Let's publish the events of an order and consume them in order. You need a running broker ([Installation](install.html)) and Pika:

```bash
pip install "pika>=1.5"
```

## Publishing

```python
import queue
import pika

credentials = pika.PlainCredentials("guest", "guest")
conn = pika.Connection(pika.ConnectionParameters("localhost", credentials=credentials))
ch = conn.channel()
ch.exchange_declare("orders", "direct", durable=True)
ch.queue_declare("billing", durable=True)
ch.queue_bind("billing", "orders", "order.paid")

# Publisher confirms arrive on a pika thread; hand them to this one.
# GuaraMQ answers every publish with its own ack or nack.
confirms = queue.Queue()
ch.confirm_delivery(lambda frame: confirms.put(frame.method))

events = [b'{"status": "created"}', b'{"status": "paid"}']

# Every event belongs to an aggregate (here, the order). Events of the
# same aggregate are delivered in order, one at a time.
for version, event in enumerate(events):
    ch.basic_publish(
        "orders", "order.paid", event,
        pika.BasicProperties(headers={
            "x-aggregate-id": "order-42",
            "x-expected-version": version,  # optional: optimistic version control
        }),
    )
for _ in events:
    method = confirms.get(timeout=10)
    if not isinstance(method, pika.spec.Basic.Ack):
        raise SystemExit(f"refused by the broker (version conflict?): {method}")
conn.close()
```

!!! note "Login"
    `guest` / `guest` is the only user of development mode, the broker's default when it runs without `--users-file` (it is also what Pika sends when you pass no credentials). If your broker uses a users file, put your user and password here; otherwise the connection is refused with `ACCESS_REFUSED`. See [Users, permissions and TLS](security.html).

Two headers do the work here:

- `x-aggregate-id` says which aggregate the event belongs to. It is required by default (see [Queues and aggregates](queues.html) to turn that off).
- `x-expected-version` is optional. It says "I expect this aggregate to be at version N". If someone else wrote first, the publish is refused (a `basic.nack` with confirms on). The first event of an aggregate uses `0`.

`confirm_delivery()` turns on publisher confirms: the broker answers only after the event is on disk (or committed by the cluster quorum). `basic_publish` returns at once, so the script waits for one ack per event before closing. A refused publish (a version conflict, for example) comes back as a `Basic.Nack`.

## Consuming

```python
import threading
import pika

credentials = pika.PlainCredentials("guest", "guest")
conn = pika.Connection(pika.ConnectionParameters("localhost", credentials=credentials))
ch = conn.channel()
ch.basic_qos(prefetch_count=10)

def handle(ch, method, props, body):
    print(props.headers["x-aggregate-id"], props.headers["x-event-version"], body)
    ch.basic_ack(method.delivery_tag)

# Deliveries run on a pika thread; the main thread just stays alive.
ch.basic_consume("billing", handle)
threading.Event().wait()
```

!!! note "Pika 1.5 and `BlockingConnection`"
    The examples use `pika.Connection`, the thread-safe connection added in Pika 1.5. `pika.BlockingConnection` still works with GuaraMQ, but Pika 1.5 marks it as deprecated and it goes away in Pika 2.0. If you are on older code: `confirm_delivery()` now takes a callback, and there is no `start_consuming()` (consumers run on their own thread).

Output:

```
order-42 1 b'{"status": "created"}'
order-42 2 b'{"status": "paid"}'
```

> if event 1 is not acked, event 2 waits. The other orders keep flowing normally.

Every delivery comes with a few extra headers: `x-event-version` (the version the broker assigned), `x-global-offset` (the position in the exchange log) and `x-lock-epoch` (a fencing token, see [Delivery](delivery.html)).

## What just happened

1. The exchange `orders` wrote both events to its log and confirmed.
2. The queue `billing` got two pointers (offsets), not two copies.
3. The queue saw both events belong to `order-42`, so it delivered the second one only after the first was acked.

## Now try this

- Run two consumers. Events of `order-42` never go to both at the same time, but `order-43` can be processed in parallel.
- Bind a new queue with `arguments={"x-replay-from": 1}`: it gets the whole history of the exchange, not just new events.
- Open [http://localhost:8080/ui](console.html) and browse the `orders` log.

Next: [how exchanges work](exchanges.html).
