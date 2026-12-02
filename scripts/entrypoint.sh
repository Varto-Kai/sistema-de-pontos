#!/bin/sh
set -eu
echo "[Kairos] Executando migracoes Alembic (upgrade head)..."
alembic upgrade head
exec "$@"
