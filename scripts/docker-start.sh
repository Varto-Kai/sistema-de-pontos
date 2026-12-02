#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

echo "========================================================"
echo "  Inicializando Kairós - Ambiente de Producao Docker"
echo "========================================================"

python3 scripts/ensure_secret_key.py

echo ""
echo "Subindo conteineres com Docker Compose..."
docker compose up -d --build

echo ""
echo "========================================================"
echo "  Kairós iniciado com sucesso!"
echo "  Frontend: http://localhost:3000"
echo "  API Docs: http://localhost:8000/docs"
echo "========================================================"
