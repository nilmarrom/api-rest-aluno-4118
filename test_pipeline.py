from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
import json
import pytest
import app
import model
import consumer
import storage

def event(**updates):
    value = dict(event_id="aluno-4118-test", sensor_id="sensor-4118",
                 timestamp=datetime.now(timezone.utc).isoformat(),
                 temperature=24, humidity=55)
    value.update(updates)
    return json.dumps(value).encode()

@pytest.mark.parametrize("body", [b"invalid", b"[]", event(humidity=101),
    event(temperature=True), event(timestamp="2026-12-22"), event(event_id=""),
    event(temperature=10**300), event(humidity=float("nan"))])
def test_invalid(body):
    with pytest.raises(model.InvalidEvent):
        model.validate(body)

def test_model():
    assert model.classify(model.validate(event()))[0] is False
    assert model.classify(model.validate(event(temperature=42)))[0] is True

def test_ack_after_commit(monkeypatch):
    ordered = []
    def persist(*args):
        ordered.append("commit")
        return True
    channel = Mock()
    channel.basic_ack.side_effect = lambda **kw: ordered.append("ack")
    monkeypatch.setattr(storage, "persist", persist)
    consumer.handle(channel, SimpleNamespace(delivery_tag=1), None, event())
    assert ordered == ["commit", "ack"]

def test_duplicate_ack(monkeypatch, capsys):
    monkeypatch.setattr(storage, "persist", lambda *args: False)
    channel = Mock()
    consumer.handle(channel, SimpleNamespace(delivery_tag=2), None, event())
    channel.basic_ack.assert_called_once_with(delivery_tag=2)
    assert "duplicado ignorado" in capsys.readouterr().out

def test_dlq_no_ack(monkeypatch):
    channel = Mock()
    persist = Mock()
    monkeypatch.setattr(storage, "persist", persist)
    consumer.handle(channel, SimpleNamespace(delivery_tag=3), None, event(humidity=-1))
    channel.basic_reject.assert_called_once_with(delivery_tag=3, requeue=False)
    channel.basic_ack.assert_not_called()
    persist.assert_not_called()

def test_db_unavailable_requeue(monkeypatch):
    monkeypatch.setattr(storage, "persist", Mock(side_effect=storage.StorageUnavailable()))
    monkeypatch.setattr(consumer.time, "sleep", lambda _: None)
    channel = Mock()
    consumer.handle(channel, SimpleNamespace(delivery_tag=4), None, event())
    channel.basic_nack.assert_called_once_with(delivery_tag=4, requeue=True)
    channel.basic_ack.assert_not_called()

def test_summary(monkeypatch):
    monkeypatch.setattr(storage, "summary", lambda: {"total_events": 2, "anomalies": 1})
    with app.app.test_client() as client:
        response = client.get("/summary")
        assert response.status_code == 200
        assert response.headers["X-Aluno"] == "aluno-4118"
        assert response.json["total_events"] == 2

def test_summary_unavailable(monkeypatch):
    monkeypatch.setattr(storage, "summary", Mock(side_effect=storage.StorageUnavailable()))
    with app.app.test_client() as client:
        response = client.get("/summary")
        assert response.status_code == 503
        assert response.json["aluno"] == "aluno-4118"
