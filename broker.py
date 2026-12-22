"""Topologia RabbitMQ na inicialização; credenciais somente por ambiente."""
import os
import pika

QUEUE = "iot.events"
DLX = "iot.dlx"
DLQ = "iot.invalid"

def connect():
    url = os.environ.get("AMQP_URL")
    if url:
        parameters = pika.URLParameters(url)
    else:
        parameters = pika.ConnectionParameters(host=os.environ["RABBITMQ_HOST"],
            port=int(os.environ.get("RABBITMQ_PORT", "5672")),
            credentials=pika.PlainCredentials(os.environ["RABBITMQ_USER"],
                                              os.environ["RABBITMQ_PASSWORD"]))
    parameters.heartbeat = 30
    parameters.blocked_connection_timeout = 30
    return pika.BlockingConnection(parameters)

def setup(channel):
    channel.exchange_declare(exchange=DLX, exchange_type="direct", durable=True)
    channel.queue_declare(queue=DLQ, durable=True)
    channel.queue_bind(queue=DLQ, exchange=DLX, routing_key=DLQ)
    channel.queue_declare(queue=QUEUE, durable=True, arguments={
        "x-dead-letter-exchange": DLX, "x-dead-letter-routing-key": DLQ})
