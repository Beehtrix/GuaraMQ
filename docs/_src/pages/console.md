# Web console

Open `http://localhost:8080/ui`. The console is embedded in the binary, works in every mode (single node and clusters), and needs nothing else installed.

## Nothing is consumed

Every view reads the log or takes a snapshot of a queue. Looking at a message never takes it from the queue and never marks it as redelivered. (In RabbitMQ, "Get messages" takes the message from the head of the queue and puts it back.)

> and you can inspect any message of the queue, not just the oldest one ;)

## What you can see

- **Overview**: exchanges, queues, messages ready and in flight, active aggregates, quarantines, DLQ, with charts of the last 10 minutes.
- **Exchanges**: publish rate, log size and integrity of each one. Inside an exchange, the **log browser**: any position, newest or oldest first, by offset, by date and time, by aggregate, or by text search over payloads and headers. Each event shows headers, properties and payload as JSON, text or hex, with a direct link.
- **Queues**: rates (publish, deliver, redeliver, ack). Inside a queue, the **inspector**: sub-queues per aggregate ordered by depth (hot keys), pending events in delivery order, in-flight deliveries with their `x-lock-epoch`, consumer and time until expiry, consumers, DLQ with reasons, and redrive per aggregate.
- **Consumer groups**: lag per partition, who owns each partition, buttons to move a group's position or delete it (see [Streams](streams.html)).
- **Cluster**: Raft groups, leaders, terms, log and applied indexes, replicas of each group.

## Login

With `--users-file`, the console asks for a login. `monitoring` users can look; `administrator` users can also redrive, purge and move consumer groups (see [Security](security.html)).

The data comes from the same [Admin HTTP API](admin-api.html) you can use from scripts.
