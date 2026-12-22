import pytest
from app import app
from db import initialize_database
from pipeline import process_event

PROJECT_ID = "4118"


@pytest.fixture
def client(tmp_path):
    database = str(tmp_path / "test.db")
    app.config["DATABASE_PATH"] = database
    initialize_database(database)
    return app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    assert response.headers["X-Project-ID"] == PROJECT_ID


def test_validation_returns_400(client):
    response = client.put("/devices/sensor-01", json={})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Campo nome obrigatorio"


def test_validation_accepts_valid_device(client):
    response = client.put("/devices/sensor-01", json={"nome": "Sensor simulado"})
    assert response.status_code == 200


def test_summary_empty(client):
    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    assert response.get_json()["processed_events"] == 0


def test_pipeline_is_idempotent(tmp_path):
    database = str(tmp_path / "pipeline.db")
    event = {"event_id": "evt-test-1", "device_id": "sensor-test",
             "temperature": 25, "humidity": 60}
    assert process_event(event, database) == "processed"
    assert process_event(event, database) == "duplicate"


def test_invalid_event_is_rejected(tmp_path):
    database = str(tmp_path / "invalid.db")
    event = {"event_id": "evt-invalid", "device_id": "sensor-test",
             "temperature": "quente", "humidity": 60}
    with pytest.raises(ValueError):
        process_event(event, database)
