# Exchange types and routing

The four AMQP exchange types work the way you know from RabbitMQ. The difference is that every one of them writes to a log first and routes pointers after.

| Type | Routes to queues whose binding... |
|---|---|
| `direct` | key equals the routing key |
| `fanout` | exists (every bound queue) |
| `topic` | pattern matches the routing key (`*` = one word, `#` = zero or more) |
| `headers` | arguments match the message headers (`x-match: all` or `any`) |

```python
ch.exchange_declare("events", "topic", durable=True)
ch.queue_bind("eu-orders", "events", "order.*.eu")
ch.queue_bind("everything", "events", "#")
```

## The default exchange

Publishing to `""` with the queue name as routing key works, like in RabbitMQ. It is a log too.

## Unroutable messages

If no queue matches, the event is still written to the log (so a queue bound later with `x-replay-from` can get it). With `mandatory=True`, you also get the usual `basic.return`.

## Headers exchange

```python
ch.exchange_declare("docs", "headers", durable=True)
ch.queue_bind("pdf-eu", "docs", arguments={"x-match": "all", "format": "pdf", "region": "eu"})
ch.queue_bind("any-pdf", "docs", arguments={"x-match": "any", "format": "pdf"})
```

Replaying a binding (`x-replay-from`) re-evaluates the headers of every historical event, so the result is the same as if the queue had been there all along.

## What is not supported

- Exchange-to-exchange bindings (`exchange.bind`).
- `basic.get` (pull one message): use `basic.consume`, or read the log with a [stream consumer](streams.html).

Next: [partitions](partitions.html).
