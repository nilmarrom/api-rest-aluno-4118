"""Persistência compartilhada. A chave primária impõe deduplicação transacional."""
import os
import psycopg
from psycopg.rows import dict_row

class StorageUnavailable(RuntimeError):
    pass

def connect():
    try:
        url = os.environ.get("DATABASE_URL")
        if url:
            return psycopg.connect(url, connect_timeout=5)
        return psycopg.connect(host=os.environ["DB_HOST"], port=os.environ.get("DB_PORT", "5432"),
            user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
            dbname=os.environ["DB_NAME"], connect_timeout=5)
    except (KeyError, psycopg.Error, ValueError):
        raise StorageUnavailable("Banco de dados indisponivel") from None

def initialize():
    with connect() as conn:
        # Serializa criação inicial caso API e consumidor comecem simultaneamente.
        conn.execute("SELECT pg_advisory_xact_lock(4118)")
        conn.execute("""CREATE TABLE IF NOT EXISTS readings (
          event_id TEXT PRIMARY KEY, sensor_id TEXT NOT NULL, observed_at TIMESTAMPTZ NOT NULL,
          temperature DOUBLE PRECISION NOT NULL, humidity DOUBLE PRECISION NOT NULL,
          anomaly BOOLEAN NOT NULL, score DOUBLE PRECISION NOT NULL,
          processed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP)""")

def persist(event, anomaly, score):
    with connect() as conn:
        row = conn.execute("""INSERT INTO readings
            (event_id,sensor_id,observed_at,temperature,humidity,anomaly,score)
            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (event_id) DO NOTHING
            RETURNING event_id""",
            (event["event_id"], event["sensor_id"], event["timestamp"],
             event["temperature"], event["humidity"], anomaly, score)).fetchone()
    # O context manager confirmou a transação antes de retornar.
    return row is not None

def summary():
    try:
        initialize()
        with connect() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute("""SELECT COUNT(*) AS total_events, COUNT(DISTINCT sensor_id) AS sensors,
                    COUNT(*) FILTER (WHERE anomaly) AS anomalies,
                    ROUND(AVG(temperature)::numeric,2)::float AS avg_temperature,
                    ROUND(AVG(humidity)::numeric,2)::float AS avg_humidity,
                    MAX(processed_at) AS last_processed_at FROM readings""")
                result = cur.fetchone()
        if result["last_processed_at"] is not None:
            result["last_processed_at"] = result["last_processed_at"].isoformat()
        return result
    except (psycopg.Error, StorageUnavailable):
        raise StorageUnavailable("Banco de dados indisponivel") from None
