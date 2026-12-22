import os
from flask import Flask, jsonify, request
import storage

app = Flask(__name__)
ALUNO = "aluno-4118"

@app.after_request
def identificar_aluno(response):
    response.headers["X-Aluno"] = ALUNO
    return response

@app.get("/health")
def health():
    return jsonify(status="ok", service=ALUNO), 503  # regressao controlada para demonstrar CI

@app.put("/devices/<device_id>")
def atualizar_device(device_id):
    dados = request.get_json(silent=True)
    nome = dados.get("nome") if isinstance(dados, dict) else None
    if not isinstance(nome, str) or not nome.strip():
        return jsonify(erro="Campo nome obrigatorio", device_id=device_id,
                       aluno=ALUNO), 400
    return jsonify(status="validado", device_id=device_id, nome=nome, aluno=ALUNO), 200

@app.get("/summary")
def summary():
    try:
        return jsonify(aluno=ALUNO, **storage.summary()), 200
    except storage.StorageUnavailable:
        return jsonify(aluno=ALUNO, erro="Banco de dados indisponivel"), 503

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")), debug=False)
