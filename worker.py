import json
import os
import time
import redis
from pipeline import process_event

PROJECT_ID = "4118"
STREAM = os.getenv("IOT_STREAM", "iot:events")
DLQ = os.getenv("IOT_DLQ", "iot:events:dlq")
GROUP = os.getenv("IOT_GROUP", "iot-processors")
CONSUMER = os.getenv("IOT_CONSUMER", "worker-1")
DATABASE_PATH = os.getenv("DATABASE_PATH", "/data/iot.db")


def main():
    client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"),
                                  decode_responses=True)
    while True:
        try:
            client.ping()
            break
        except redis.RedisError:
            print("Aguardando Redis...", flush=True)
            time.sleep(2)
    try:
        client.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
    except redis.exceptions.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise
    print(f"[{PROJECT_ID}] Consumidor iniciado; grupo={GROUP}", flush=True)
    while True:
        batches = client.xreadgroup(GROUP, CONSUMER, {STREAM: ">"}, count=10, block=5000)
        for _, messages in batches:
            for message_id, fields in messages:
                raw = fields.get("payload", "")
                try:
                    event = json.loads(raw)
                    result = process_event(event, DATABASE_PATH)
                    if result == "duplicate":
                        print(f"[{PROJECT_ID}] DUPLICADO IGNORADO event_id={event.get('event_id')}", flush=True)
                    else:
                        print(f"[{PROJECT_ID}] EVENTO PROCESSADO event_id={event['event_id']}", flush=True)
                    # ACK ocorre somente depois do processamento ou da deteccao da duplicidade.
                    client.xack(STREAM, GROUP, message_id)
                except (ValueError, json.JSONDecodeError, TypeError) as exc:
                    client.xadd(DLQ, {"payload": raw, "reason": str(exc), "project_id": PROJECT_ID})
                    # O evento so e confirmado apos sua gravacao bem-sucedida na DLQ.
                    client.xack(STREAM, GROUP, message_id)
                    print(f"[{PROJECT_ID}] EVENTO INVALIDO ENCAMINHADO A DLQ id={message_id} motivo={exc}", flush=True)


if __name__ == "__main__":
    main()
