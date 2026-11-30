# Dead letters and redrive

Some events just do not work: a bug, bad data, a dependency that is down for hours. After `x-max-retries` deliveries (or a `basic.reject`), the event becomes a dead letter.

## Quarantine: why the aggregate stops

Here is the Event Sourcing catch: if event 5 of `order-42` failed, delivering event 6 would apply changes on top of a state that never got event 5. So by default the whole aggregate goes into **quarantine**:

- event 5 goes to the DLQ;
- events 6, 7, ... of `order-42`, including future ones, wait in the DLQ too, in order;
- every other aggregate keeps flowing normally.

That is the `cascade-aggregate` policy (default). If your events are independent, use `x-dlq-policy: message-only`: only the failed event is moved and the aggregate continues with the next one.

## The DLQ stores pointers too

Dead letters are pointers to the log, like everything else, with the reason, the retry count and the time. The reasons are `max_retries_exceeded`, `rejected_no_requeue`, `ack_timeout` and `preceding_event_dead_lettered` (an event that waited behind a quarantined one). If you set `x-dead-letter-exchange`, a copy of the event is also published there, with these headers:

| Header | Value |
|---|---|
| `x-original-queue` | The queue where it died |
| `x-original-exchange` | The exchange it came from |
| `x-dlq-reason` | Why |
| `x-retry-count` | How many deliveries |
| `x-failed-at` | When (AMQP timestamp) |

## Redrive

Fixed the bug? Redrive the aggregate (or the whole queue):

```bash
curl -X POST localhost:8080/admin/queues/billing/redrive \
     -H 'content-type: application/json' -d '{"aggregate_id": "order-42"}'
```

The aggregate goes to `draining` state: its dead events are delivered again, in order, and once the DLQ is empty for it, it is back to normal. Without `aggregate_id`, every quarantined aggregate of the queue is redriven.

The [web console](console.html) shows the DLQ of each queue with reasons, and has a redrive button per aggregate.

## Metrics to watch

`broker_queue_quarantined_aggregates`, `broker_queue_dlq_pointers` and `broker_queue_dead_lettered_total` (see [Monitoring](monitoring.html)). A quarantined aggregate means a customer waiting, so alert on it.

Next: [idempotent publishing](idempotency.html).
