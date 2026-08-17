#!/bin/sh
set -e

# Railway asigna el puerto en PORT y no acepta que el proceso escuche en otro.
# En local no existe esa variable y se usa APP_PORT.
PUERTO="${PORT:-${APP_PORT:-8080}}"

# --workers 1 a proposito: el rate limit lleva su contador en memoria del
# proceso, asi que varios workers multiplicarian el limite real. Para escalar,
# lo correcto es subir replicas en Railway y mover el contador a Redis, no
# subir workers aqui.
exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "$PUERTO" \
    --workers 1 \
    --proxy-headers \
    --forwarded-allow-ips '*' \
    --no-server-header
