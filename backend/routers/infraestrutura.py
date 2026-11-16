"""
Módulo de Infraestrutura, Telemetria & Hardening de Segurança HTTP (TASK-099).
Em conformidade com a ADR-002, Portaria MTP nº 671/2021 e AGENTS.md.
"""
import os
import time
import logging
from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("kairos.infra")
router = APIRouter(tags=["Infraestrutura & Telemetria"])

_RATE_LIMIT_STORE: dict[str, list[float]] = {}
_RATE_LIMIT_CONFIG = {
    "/api/admissoes/publico": (30, 60),  # Máximo de 30 reqs/min para endpoints públicos
}


def setup_security_hardening(app: FastAPI) -> None:
    """Configura middlewares de cabeçalhos de segurança e rate limiting defensivo."""
    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.middleware("http")
    async def rate_limit_middleware(request: Request, call_next):
        path = request.url.path
        client_ip = request.client.host if request.client else "127.0.0.1"

        if client_ip in ("testclient", "localhost") and os.getenv("TESTING") == "true":
            return await call_next(request)

        for prefix, (max_reqs, window_sec) in _RATE_LIMIT_CONFIG.items():
            if path.startswith(prefix) and request.method == "POST":
                now = time.time()
                key = f"{client_ip}:{prefix}"
                timestamps = [t for t in _RATE_LIMIT_STORE.get(key, []) if now - t < window_sec]
                if len(timestamps) >= max_reqs:
                    logger.warning(f"Rate limit excedido para IP {client_ip} na rota {path}")
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Muitas requisições. Aguarde um minuto antes de tentar novamente."}
                    )
                timestamps.append(now)
                _RATE_LIMIT_STORE[key] = timestamps
                break

        return await call_next(request)


@router.get("/api/health")
def healthcheck():
    """Endpoint de telemetria e sondagem de saúde para orquestradores e Docker (TASK-099)."""
    return {
        "status": "healthy",
        "app": "Kairós",
        "versao": "1.3.0",
        "compliance": "Portaria MTP nº 671/2021"
    }
