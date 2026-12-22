from datetime import datetime, timezone
import sqlite3
from db import connect, initialize_database

REQUIRED_FIELDS = {"event_id", "device_id", "temperature", "humidity"}


def validate_event(event):
    if not isinstance(event, dict):
        raise ValueError("Evento deve ser um objeto JSON")
    missing = REQUIRED_FIELDS - event.keys()
    if missing:
        raise ValueError("Campos ausentes: " + ", ".join(sorted(missing)))
    if not isinstance(event["event_id"], str) or not event["event_id"].strip():
        raise ValueError("event_id deve ser uma string nao vazia")
    if not isinstance(event["device_id"], str) or not event["device_id"].strip():
        raise ValueError("device_id deve ser uma string nao vazia")
    try:
        temperature = float(event["temperature"])
        humidity = float(event["humidity"])
    except (TypeError, ValueError):
        raise ValueError("temperature e humidity devem ser numericos")
    if not -40 <= temperature <= 85:
        raise ValueError("temperature fora do intervalo permitido (-40 a 85 C)")
    if not 0 <= humidity <= 100:
        raise ValueError("humidity fora do intervalo permitido (0 a 100%)")
    return {
        "event_id": event["event_id"].strip(),
        "device_id": event["device_id"].strip(),
        "temperature": temperature,
        "humidity": humidity,
    }


def process_event(event, database_path=None):
    normalized = validate_event(event)
    initialize_database(database_path)
    try:
        with connect(database_path) as conn:
            conn.execute(
                """INSERT INTO events
                   (event_id, device_id, temperature, humidity, processed_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    normalized["event_id"],
                    normalized["device_id"],
                    normalized["temperature"],
                    normalized["humidity"],
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            conn.commit()
        return "processed"
    except sqlite3.IntegrityError:
        return "duplicate"
