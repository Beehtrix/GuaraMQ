# Installation

GuaraMQ is a single binary written in Rust. No JVM, no Erlang, no external database (unless you want one).

## Build from source

You need a recent Rust toolchain ([rustup](https://rustup.rs) is the easiest way).

```bash
git clone https://github.com/VictorCarlquist/GuaraMQ.git
cd GuaraMQ
cargo build --release
./target/release/guaramq --data-dir ./data
```

That is it: a single node using the `fs_log` storage, listening on the default ports.

## Docker

```bash
docker build -t guaramq .
docker run -p 5672:5672 -p 8080:8080 -v guaramq-data:/data guaramq
```

The image keeps its data in `/data`, so mount a volume there if you want it to survive the container.

## Ports

| Port | What |
|---|---|
| 5672 | AMQP 0-9-1 and AMQP 1.0 (the broker detects the protocol) |
| 5671 | AMQPS, when TLS is on (see [Security](security.html)) |
| 8080 | Admin API, [web console](console.html), Prometheus `/metrics`, KEDA HTTP scaler |
| 9090 | KEDA External Scaler (gRPC); pass an empty `--grpc-addr` to turn it off |

## Every option

```bash
./target/release/guaramq --help
```

Every option also works as an environment variable: `--data-dir` becomes `GUARAMQ_DATA_DIR`, `--storage-backend` becomes `GUARAMQ_STORAGE_BACKEND`, and so on. Command line wins over the environment. The full list is in [Configuration](configuration.html).

## Check that it is alive

```bash
curl localhost:8080/health          # ok
open http://localhost:8080/ui       # the web console
```

!!! tip
    Without `--users-file` the broker runs in development mode: one user (`guest`/`guest`) with full access and an open admin port. Fine on your laptop, not in production. See [Users, permissions and TLS](security.html).

Next: [publish and consume your first events](tutorial.html).
