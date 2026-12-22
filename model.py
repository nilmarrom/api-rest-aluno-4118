"""Modelo estatístico de detecção de anomalias, calibrado em dados sintéticos."""
from datetime import datetime, timezone
import json
import math
import random
import re
import statistics

ID = re.compile(r"[A-Za-z0-9_-]{1,100}\Z")

class InvalidEvent(ValueError):
    pass

def validate(body):
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError, TypeError):
        raise InvalidEvent("JSON invalido") from None
    if not isinstance(data, dict):
        raise InvalidEvent("Objeto JSON obrigatorio")
    for field in ("event_id", "sensor_id"):
        if not isinstance(data.get(field), str) or not ID.fullmatch(data[field]):
            raise InvalidEvent(f"{field} invalido")
    for field, low, high in (("temperature", -50, 100), ("humidity", 0, 100)):
        value = data.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidEvent(f"{field} invalido")
        if not low <= value <= high or not math.isfinite(value):
            raise InvalidEvent(f"{field} fora da faixa fisica")
    try:
        timestamp = datetime.fromisoformat(data["timestamp"])
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise InvalidEvent("timestamp ISO 8601 com fuso obrigatorio") from None
    return {"event_id": data["event_id"], "sensor_id": data["sensor_id"],
            "temperature": float(data["temperature"]), "humidity": float(data["humidity"]),
            "timestamp": timestamp.astimezone(timezone.utc)}

def train():
    rng = random.Random(4118)
    temperatures = [rng.gauss(24, 1.5) for _ in range(400)]
    humidities = [rng.gauss(55, 5) for _ in range(400)]
    return [(statistics.mean(x), statistics.pstdev(x)) for x in (temperatures, humidities)]

BASELINE = train()

def classify(event):
    """Distância padronizada do modelo gaussiano; sinaliza desvios >= 3 sigma."""
    scores = [abs((event[k]-mean)/std) for k, (mean, std)
              in zip(("temperature", "humidity"), BASELINE)]
    score = max(scores)
    return score >= 3, round(score, 4)
