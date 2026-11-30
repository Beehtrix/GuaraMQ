# Partitions

One exchange has one writer, its log. That is what makes versions contiguous and ordering simple, and it is fast (group commit), but at some point a single log is the bottleneck. Partitions split it.

```python
ch.exchange_declare("orders", "direct", durable=True, arguments={"x-partitions": 8})
```

Now `orders` is a logical exchange backed by 8 physical logs (`orders~p0` ... `orders~p7`), each with its own writer. Clients only see `orders`: you publish to it, bind to it, consume from queues bound to it. Nothing changes in your code.

## How events are split

By a stable hash of the `x-aggregate-id`. An aggregate always lands on the same partition, so its ordering and its version control stay exactly the same. Events without an aggregate are spread by message id, or round robin when they have none.

## What changes

- Offsets are per partition: `x-global-offset` is the position inside that partition's log.
- [Stream consumer groups](streams.html) split partitions among their members, like Kafka.
- The [web console](console.html) shows each partition separately.

## Rules

- `x-partitions` is set at declare time (1 to 256) and does not change later.
- Partition names (`orders~p3`) are internal: deleting, configuring or binding them directly is refused. Always use the logical name.
- Retention, compression and storage options apply to every partition.

!!! tip
    Partitions scale writes inside one node or one Raft group. To spread work across nodes, see [Multi-Raft](multi-raft.html).

Next: [retention](retention.html).
