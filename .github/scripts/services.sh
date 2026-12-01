#!/usr/bin/env bash
# PostgreSQL and S3 for the tests, with the names and ports of the local
# setup: the e2e tests run `docker exec guaramq-pg psql` to inspect and break
# the database. MinIO no longer publishes images; RustFS speaks the same S3
# API. `start` returns at once (the containers boot while Rust compiles);
# `wait` blocks until both answer.
set -euo pipefail

case "${1:-}" in
  start)
    docker run -d --name guaramq-pg -p 127.0.0.1:55432:5432 \
      -e POSTGRES_USER=guaramq -e POSTGRES_PASSWORD=guaramq -e POSTGRES_DB=guaramq \
      postgres:16-alpine@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d
    docker run -d --name guaramq-minio -p 127.0.0.1:59000:9000 \
      -e RUSTFS_ACCESS_KEY=guaramq -e RUSTFS_SECRET_KEY=guaramq123 \
      rustfs/rustfs@sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c
    ;;
  wait)
    for _ in $(seq 1 60); do
      if docker exec guaramq-pg pg_isready -U guaramq -q && curl -s -o /dev/null 127.0.0.1:59000; then
        exit 0
      fi
      sleep 1
    done
    echo "services did not start"
    docker logs guaramq-pg
    docker logs guaramq-minio
    exit 1
    ;;
  *)
    echo "usage: $0 start|wait" >&2
    exit 2
    ;;
esac
