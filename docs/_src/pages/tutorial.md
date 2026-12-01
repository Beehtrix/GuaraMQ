# Tutorial: your first app

Let's publish the events of an order and consume them in order. You need a running broker ([Installation](install.html)) and Pika:

```bash
pip install pika
```

## Publishing

```python
import pika

credentials = pika.PlainCredentials("guest", "guest")
conn = pika.BlockingConnection(pika.ConnectionParameters("localhost", credentials=credentials))
ch = conn.channel()
ch.exchange_declare("orders", "direct", durable=True)
ch.queue_declare("billing", durable=True)
ch.queue_bind("billing", "orders", "order.paid")
ch.confirm_delivery()

# Every event belongs to an aggregate (here, the order). Events of the
# same aggregate are delivered in order, one at a time.
for version, event in enumerate([b'{"status": "created"}', b'{"status": "paid"}']):
    ch.basic_publish(
        "orders", "order.paid", event,
        pika.BasicProperties(headers={
            "x-aggregate-id": "order-42",
            "x-expected-version": version,  # optional: optimistic version control
        }),
    )
conn.close()
```

!!! note "Login"
    `guest` / `guest` is the only user of development mode, the broker's default when it runs without `--users-file` (it is also what Pika sends when you pass no credentials). If your broker uses a users file, put your user and password here; otherwise the connection is refused with `ACCESS_REFUSED`. See [Users, permissions and TLS](security.html).

Two headers do the work here:

- `x-aggregate-id` says which aggregate the event belongs to. It is required by default (see [Queues and aggregates](queues.html) to turn that off).
- `x-expected-version` is optional. It says "I expect this aggregate to be at version N". If someone else wrote first, the publish is refused (a `basic.nack` with confirms on). The first event of an aggregate uses `0`.

`confirm_delivery()` turns on publisher confirms: the broker answers only after the event is on disk (or committed by the cluster quorum).

## Consuming

```python
import pika

credentials = pika.PlainCredentials("guest", "guest")
conn = pika.BlockingConnection(pika.ConnectionParameters("localhost", credentials=credentials))
ch = conn.channel()
ch.basic_qos(prefetch_count=10)

def handle(ch, method, props, body):
    print(props.headers["x-aggregate-id"], props.headers["x-event-version"], body)
    ch.basic_ack(method.delivery_tag)

ch.basic_consume("billing", handle)
ch.start_consuming()
```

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
