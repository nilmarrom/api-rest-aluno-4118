import os
from flask import Flask, jsonify, request
from db import connect, initialize_database

PROJECT_ID = "4118"
app = Flask(__name__)
DATABASE_PATH = os.getenv("DATABASE_PATH", "/data/iot.db")
app.config["DATABASE_PATH"] = DATABASE_PATH
initialize_database(DATABASE_PATH)


@app.after_request
def identify_project(response):
    response.headers["X-Project-ID"] = PROJECT_ID
    return response


@app.get("/health")
def health():
    return jsonify(status="ok", service="empreendaiot-cloud", project_id=PROJECT_ID), 200


@app.put("/devices/<device_id>")
def update_device(device_id):
    data = request.get_json(silent=True)
    name = data.get("nome") if isinstance(data, dict) else None
    if not isinstance(name, str) or not name.strip():
        return jsonify(error="Campo nome obrigatorio", device_id=device_id), 400
    return jsonify(status="validated", device_id=device_id, nome=name.strip()), 200


@app.get("/api/v1/summary")
def summary():
    database_path = app.config["DATABASE_PATH"]
    with connect(database_path) as conn:
        totals = conn.execute("""
            SELECT COUNT(*) AS processed_events,
                   ROUND(AVG(temperature), 2) AS average_temperature,
                   ROUND(AVG(humidity), 2) AS average_humidity,
                   MIN(temperature) AS min_temperature,
                   MAX(temperature) AS max_temperature,
                   MAX(processed_at) AS last_processed_at
            FROM events
        """).fetchone()
        devices = conn.execute(
            "SELECT COUNT(DISTINCT device_id) FROM events"
        ).fetchone()[0]
    return jsonify(
        project_id=PROJECT_ID,
        processed_events=totals["processed_events"],
        devices=devices,
        average_temperature=totals["average_temperature"],
        average_humidity=totals["average_humidity"],
        min_temperature=totals["min_temperature"],
        max_temperature=totals["max_temperature"],
        last_processed_at=totals["last_processed_at"],
    ), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")), debug=False)
