import os
import sqlite3
from pathlib import Path


def connect(database_path=None):
    path = database_path or os.getenv("DATABASE_PATH", "/data/iot.db")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database(database_path=None):
    with connect(database_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                processed_at TEXT NOT NULL
            )
        """)
        conn.commit()
