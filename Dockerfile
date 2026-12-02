# ==============================================================================
# Dockerfile Backend - Kairós (FastAPI + Python 3.12)
# ==============================================================================
FROM python:3.12-slim as base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=America/Sao_Paulo

WORKDIR /app

# Instala curl para healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia código da aplicação e migrações Alembic
COPY alembic.ini .
COPY alembic/ ./alembic/
COPY scripts/entrypoint.sh /app/entrypoint.sh
COPY backend/ ./backend/
COPY reset_ambiente.py .

# Cria usuário de serviço sem privilégios de root (segurança)
RUN chmod +x /app/entrypoint.sh && \
    useradd -m -u 1001 kairosuser && \
    mkdir -p /app/storage && \
    chown -R kairosuser:kairosuser /app

USER kairosuser

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
