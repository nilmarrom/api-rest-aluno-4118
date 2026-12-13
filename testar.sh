#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py > servidor.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT

ready=0
for i in {1..30}; do
    if ! kill -0 "$pid" 2>/dev/null; then
        cat servidor.log >&2
        exit 1
    fi
    if curl -fsS --noproxy '*' http://127.0.0.1:8080/health >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 1
done
if [ "$ready" -ne 1 ]; then
    cat servidor.log >&2
    exit 1
fi

{
    printf 'aluno-4118 | GET /health\n'
    curl -v --noproxy '*' http://127.0.0.1:8080/health
    printf '\n\naluno-4118 | PUT invalido (sem nome)\n'
    curl -v --noproxy '*' -X PUT \
      http://127.0.0.1:8080/devices/aluno-4118 \
      -H 'Content-Type: application/json' -d '{}'
    printf '\n'
} 2>&1 | tee evidencias-aluno-4118.txt

grep -Eq '^< HTTP/[0-9.]+ 200' evidencias-aluno-4118.txt
grep -Eq '^< HTTP/[0-9.]+ 400' evidencias-aluno-4118.txt
printf '\nTestes confirmados. Arquivo: %s/evidencias-aluno-4118.txt\n' "$PWD"
