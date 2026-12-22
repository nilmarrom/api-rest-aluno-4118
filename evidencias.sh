#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
log=evidencias-aluno-4118.txt
dlq_count() {
  docker compose exec -T broker rabbitmqctl -q list_queues name messages_ready |
    awk '$1=="iot.invalid" {n=$2} END{print n+0}'
}
get_summary() { curl -fsS --max-time 5 http://127.0.0.1:8080/summary; }
{
  echo "aluno-4118 | $(date -u +%FT%TZ) | verificacao real"
  echo "=== Contêiner ==="
  docker history api-rest-aluno-4118:1.0.0
  id="$(docker compose ps -q api)"
  docker exec "$id" whoami
  test "$(docker exec "$id" whoami)" = appuser
  echo "=== HTTP 200 ==="
  curl -v -f http://127.0.0.1:8080/health
  echo; echo "=== HTTP 400 ==="
  status="$(curl -v -sS -o /tmp/response-4118.json -w '%{http_code}' -X PUT \
    http://127.0.0.1:8080/devices/aluno-4118 -H 'Content-Type: application/json' -d '{}')"
  cat /tmp/response-4118.json; echo
  test "$status" = 400
  baseline="$(get_summary)"
  dlq_before="$(dlq_count)"
  echo "Resumo anterior: $baseline"
  echo "DLQ anterior: $dlq_before"
  docker compose run --rm -T --no-deps simulator
  ready=0
  for i in $(seq 1 60); do
    current="$(get_summary)"
    if python3 - "$baseline" "$current" <<'PY'
import json,sys
a,b=map(json.loads,sys.argv[1:])
assert b["total_events"] == a["total_events"] + 2
assert b["anomalies"] == a["anomalies"] + 1
PY
    then
      if test "$(dlq_count)" -eq "$((dlq_before+1))"; then ready=1; break; fi
    fi
    sleep 2
  done
  test "$ready" = 1
  echo "=== Logs do consumidor ==="
  logs="$(docker compose logs --no-color consumer)"
  printf '%s\n' "$logs"
  grep -Fq 'evento duplicado ignorado' <<<"$logs"
  grep -Fq 'DLQ evento invalido isolado' <<<"$logs"
  grep -Fq 'ACK apos processamento' <<<"$logs"
  echo "=== Fila de quarentena ==="
  docker compose exec -T broker rabbitmqctl -q list_queues name messages_ready
  echo "=== Resumo processado: API em contêiner local ao runner ==="
  curl -v -f http://127.0.0.1:8080/summary
  echo; echo "=== Validacao final: 2 novos eventos, 1 anomalia, 1 DLQ, duplicado nao contado ==="
} 2>&1 | tee "$log"
