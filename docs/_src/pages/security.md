# Users, permissions and TLS

Out of the box GuaraMQ runs in development mode: one user (`guest`/`guest`) with full access and an open admin port. For anything shared, give it a users file.

## Users file

```json
{"users": [
  {"name": "admin", "password_hash": "<output of guaramq hash-password>", "tags": ["administrator"],
   "permissions": {"configure": ".*", "write": ".*", "read": ".*"}},
  {"name": "billing", "password_hash": "...", "tags": ["monitoring"],
   "permissions": {"configure": "^billing\\.", "write": "^$", "read": "^(orders|billing\\..*)$"}}
]}
```

```bash
guaramq hash-password 'my secret'             # PBKDF2-SHA256 with salt
guaramq --users-file users.json ...
```

The file is reloaded by itself when it changes. No restart.

## Permissions

The same model as RabbitMQ: three regular expressions over resource names (the default exchange is `amq.default`).

| Permission | Allows |
|---|---|
| `configure` | Declare and delete exchanges and queues |
| `write` | Publish to an exchange; bind *to* a queue |
| `read` | Consume and purge a queue; bind *from* an exchange |

They apply to AMQP 0-9-1, AMQP 1.0 (SASL PLAIN) and every cluster mode.

## Admin and console

The admin port asks for HTTP Basic login. Users tagged `monitoring` can read; `administrator` can act (redrive, purge, configure, backup, membership). Every administrative action and every refusal is logged with the `audit` target (user, route, result). `/health` stays open for probes.

## TLS

```bash
guaramq --tls-cert server.pem --tls-key server-key.pem ...
```

- AMQPS on `--amqps-addr` (`0.0.0.0:5671`), admin and console over HTTPS.
- `--tls-client-ca ca.pem` requires client certificates (mutual TLS). Authorization still comes from the user credentials.
- `--amqp-plain false` closes the plain AMQP port.
- S3 tiering accepts `https://` endpoints, validated against `--s3-ca-file` or the system CAs.

!!! warning
    Traffic between cluster nodes (Raft and the internal bus) and the KEDA gRPC scaler are not encrypted yet. Keep them on an internal network.
