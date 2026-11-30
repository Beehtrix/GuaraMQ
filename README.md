![GuaraMQ](image.png)

# GuaraMQ

Broker de mensagens com foco em Event Sourcing, compatível com
**Pika (AMQP 0-9-1)** e **AMQP 1.0**.

Ele é inspirado no RabbitMQ e Kafka. As exchanges armazenam todas as mensagens como um log, e as filas são ponteiros para os dados armazenados na Exchange.
> sim, os dados não são duplicados em cada fila como um fanout ;)

O GuaraMQ consegue gerenciar automaticamenta as agregações para um consumidor.

## Executar

```bash
cargo build --release
./target/release/guaramq --data-dir ./data            # single-node (fs_log)
./target/release/guaramq --help                       # todas as opções (também via GUARAMQ_*)
```

Modos (`--storage-backend`): `fs_log` (padrão), `embedded_kv`, `hybrid`, `postgres`
(N réplicas sobre PostgreSQL HA com lease) e `raft` (cluster Raft de 3/5 nós; com
`--raft-groups N`, Multi-Raft). Arquitetura: [`ARCHITECTURE.md`](ARCHITECTURE.md) (em inglês).
Portas: 5672 AMQP, 8080 admin/KEDA/Prometheus, 9090 KEDA External Scaler gRPC.

# Como executar o GuaraMQ

Com Docker:

```bash
docker build -t guaramq .
docker run -p 5672:5672 -p 8080:8080 -v guaramq-data:/data guaramq
```

Um cluster Raft com 3 nós na mesma máquina (cada nó com suas portas e seu diretório):

```bash
PEERS="1=127.0.0.1:7001@127.0.0.1:5672@127.0.0.1:8080@127.0.0.1:9090,\
2=127.0.0.1:7002@127.0.0.1:5673@127.0.0.1:8081@127.0.0.1:9091,\
3=127.0.0.1:7003@127.0.0.1:5674@127.0.0.1:8082@127.0.0.1:9092"

for i in 1 2 3; do
  ./target/release/guaramq --storage-backend raft --raft-node-id $i --raft-peers "$PEERS" \
    --raft-addr 127.0.0.1:700$i --amqp-addr 127.0.0.1:567$((1 + i)) \
    --admin-addr 127.0.0.1:808$((i - 1)) --grpc-addr 127.0.0.1:909$((i - 1)) \
    --data-dir ./data/n$i &
done
```

Pode conectar em qualquer nó, quem não é líder encaminha para o líder.

# Exemplo de código em python

Publicando eventos de um pedido:

```python
import pika

conn = pika.BlockingConnection(pika.ConnectionParameters("localhost"))
ch = conn.channel()
ch.exchange_declare("pedidos", "direct", durable=True)
ch.queue_declare("faturamento", durable=True)
ch.queue_bind("faturamento", "pedidos", "pedido.pago")
ch.confirm_delivery()

# Cada evento pertence a um agregado (aqui, o pedido). Os eventos de um
# mesmo agregado são entregues em ordem, um de cada vez.
for versao, evento in enumerate([b'{"status": "criado"}', b'{"status": "pago"}']):
    ch.basic_publish(
        "pedidos", "pedido.pago", evento,
        pika.BasicProperties(headers={
            "x-aggregate-id": "pedido-42",
            "x-expected-version": versao,  # opcional: controle otimista de versão
        }),
    )
conn.close()
```

E consumindo:

```python
import pika

conn = pika.BlockingConnection(pika.ConnectionParameters("localhost"))
ch = conn.channel()
ch.basic_qos(prefetch_count=10)

def tratar(ch, method, props, body):
    print(props.headers["x-aggregate-id"], props.headers["x-event-version"], body)
    ch.basic_ack(method.delivery_tag)

ch.basic_consume("faturamento", tratar)
ch.start_consuming()
```

Saída:

```
pedido-42 1 b'{"status": "criado"}'
pedido-42 2 b'{"status": "pago"}'
```

> se o evento 1 não for confirmado, o 2 espera. Os outros pedidos continuam andando normalmente.

# Url da interface.

http://localhost:8080/ui

Dá para ver exchanges, filas, consumer groups e o cluster, inspecionar qualquer mensagem da fila (não só a mais antiga ;) e fazer redrive da DLQ. Com `--users-file`, pede login.

# Arquitetura

```mermaid
flowchart LR
    P[Publicador] -->|publica| X[Exchange]
    X -->|fsync| L[(Log em arquivos<br/>segmentos no disco)]
    X -->|ponteiro: offset| Q1[Fila faturamento]
    X -->|ponteiro: offset| Q2[Fila auditoria]
    Q1 -->|entrega| C1[Consumidor]
    Q2 -->|entrega| C2[Consumidor]
    L -.->|lê o evento pelo offset| C1
    L -.->|lê o evento pelo offset| C2
```

O publicador manda o evento para a exchange, que grava no log (com fsync) e só depois confirma. As filas
guardam apenas o offset do evento no log; na hora de entregar, o evento é lido direto do arquivo. Por isso
uma mensagem roteada para 10 filas ocupa espaço uma vez só. Mais detalhes no [`ARCHITECTURE.md`](ARCHITECTURE.md).

# Outras features

- Retenção por tempo ou tamanho (`x-retention-ms`, `x-retention-bytes`)
- Partições por exchange (`x-partitions`) para escrever em paralelo
- Idempotência: reenviar com o mesmo `x-message-id` não duplica
- DLQ com quarentena por agregado e redrive
- Transações (`tx.select`), para consumir → processar → publicar exatamente uma vez
- Consumer groups lendo a exchange como stream, estilo Kafka (`x-consumer-group`)
- Cluster com PostgreSQL ou Raft/Multi-Raft, com membership dinâmica
- Backup incremental e restore em ponto no tempo
- Tiering dos segmentos antigos para S3
- TLS, usuários e permissões, métricas para Prometheus e scaler para o KEDA



