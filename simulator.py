"""Gera lote de mensagens fictícias: normal, duplicada, anômala e inválida."""
import json
import uuid
from datetime import datetime, timezone
import pika
import broker

def events():
    prefix = f"aluno-4118-{uuid.uuid4().hex}"
    now = datetime.now(timezone.utc).isoformat()
    normal = {"event_id": prefix+"-1", "sensor_id": "sensor-simulado-4118",
              "temperature": 24.0, "humidity": 55.0, "timestamp": now}
    anomaly = dict(normal, event_id=prefix+"-2", temperature=42.0)
    invalid = dict(normal, event_id=prefix+"-3", humidity=150.0)
    return [normal, dict(normal), anomaly, invalid]

def main():
    with broker.connect() as connection:
        channel = connection.channel()
        broker.setup(channel)
        channel.confirm_delivery()
        for event in events():
            channel.basic_publish(exchange="", routing_key=broker.QUEUE,
                body=json.dumps(event).encode("utf-8"), mandatory=True,
                properties=pika.BasicProperties(delivery_mode=2, content_type="application/json",
                                               message_id=event["event_id"]))
            print(f"aluno-4118 publicado event_id={event['event_id']}", flush=True)

if __name__ == "__main__":
    main()
