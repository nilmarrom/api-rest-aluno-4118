"""Consumidor manual: valida, classifica, commita e somente então confirma."""
import time
import pika
import psycopg
import broker
import storage
from model import InvalidEvent, validate, classify

ALUNO = "aluno-4118"

def handle(channel, method, properties, body):
    try:
        event = validate(body)
    except InvalidEvent as error:
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        print(f"{ALUNO} DLQ evento invalido isolado: {error}", flush=True)
        return
    try:
        anomaly, score = classify(event)
        inserted = storage.persist(event, anomaly, score)
    except (psycopg.Error, storage.StorageUnavailable):
        print(f"{ALUNO} banco indisponivel; evento sera reprocessado", flush=True)
        time.sleep(2)
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        return
    if inserted:
        print(f"{ALUNO} evento processado event_id={event['event_id']} anomalia={anomaly} COMMIT", flush=True)
    else:
        print(f"{ALUNO} evento duplicado ignorado event_id={event['event_id']}", flush=True)
    channel.basic_ack(delivery_tag=method.delivery_tag)
    print(f"{ALUNO} ACK apos processamento event_id={event['event_id']}", flush=True)

def run():
    while True:
        connection = None
        try:
            storage.initialize()
            connection = broker.connect()
            channel = connection.channel()
            broker.setup(channel)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=broker.QUEUE, on_message_callback=handle, auto_ack=False)
            print(f"{ALUNO} consumidor pronto", flush=True)
            channel.start_consuming()
        except (pika.exceptions.AMQPError, psycopg.Error, storage.StorageUnavailable, KeyError, OSError):
            # Não imprimir URLs nem exceções com dados de autenticação.
            print(f"{ALUNO} conexao indisponivel; nova tentativa", flush=True)
            time.sleep(3)
        finally:
            if connection is not None and connection.is_open:
                try:
                    connection.close()
                except pika.exceptions.AMQPError:
                    pass

if __name__ == "__main__":
    run()
