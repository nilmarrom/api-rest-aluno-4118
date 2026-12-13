from app import app

ALUNO_ID = "aluno-4118"


def test_health_aluno_4118():
    with app.test_client() as client:
        resposta = client.get("/health")
    assert resposta.status_code == 200
    assert resposta.get_json()["status"] == "ok"
    assert resposta.headers["X-Aluno"] == ALUNO_ID
    # Falha proposital do Lab 2: corrigir a expectativa para ALUNO_ID.
    assert resposta.get_json()["service"] == ALUNO_ID + "-incorreto"


def test_put_invalido_aluno_4118():
    with app.test_client() as client:
        resposta = client.put(f"/devices/{ALUNO_ID}", json={})
    assert resposta.status_code == 400
    assert resposta.headers["X-Aluno"] == ALUNO_ID
    assert resposta.get_json()["device_id"] == ALUNO_ID
    assert resposta.get_json()["aluno"] == ALUNO_ID
    assert resposta.get_json()["erro"] == "Campo nome obrigatorio"


def test_put_valido_aluno_4118():
    with app.test_client() as client:
        resposta = client.put(f"/devices/{ALUNO_ID}", json={"nome": "Sensor simulado"})
    assert resposta.status_code == 200
    assert resposta.get_json()["device_id"] == ALUNO_ID
    assert resposta.get_json()["aluno"] == ALUNO_ID
    assert resposta.get_json()["nome"] == "Sensor simulado"
