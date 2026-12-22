import json
import os
import time
import redis

PROJECT_ID = "4118"
STREAM = os.getenv("IOT_STREAM", "iot:events")
client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"), decode_responses=True)

while True:
    try:
        client.ping()
        break
    except redis.RedisError:
        print("Aguardando Redis...", flush=True)
        time.sleep(2)

events = [
    {"event_id": "evt-4118-001", "device_id": "sensor-sala-01", "temperature": 24.7, "humidity": 56.2},
    {"event_id": "evt-4118-001", "device_id": "sensor-sala-01", "temperature": 24.7, "humidity": 56.2},
    {"event_id": "evt-4118-002", "device_id": "sensor-lab-02", "temperature": 26.1, "humidity": 61.0},
    {"event_id": "evt-4118-003", "device_id": "sensor-lab-03", "temperature": "temperatura-desconhecida", "humidity": 50}
]

for event in events:
    message_id = client.xadd(STREAM, {"payload": json.dumps(event)})
    print(f"[{PROJECT_ID}] PUBLICADO event_id={event['event_id']} redis_id={message_id}", flush=True)
