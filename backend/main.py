import os, time, logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from .core.exceptions import DomainError
from .database import init_db, engine, IS_POSTGRES
from .routers import auth_lgpd, rep_p, ptrp, fiscal, migracao
from .routers.dependencies import get_current_user, require_role, get_identidade_repo, get_email_sender
from .domains.identidade import LoginRequest, ConsentimentoLGPDRequest, provisionar_admin_day_zero
from .domains.rep_p import RegistroPontoRequest, SincronizarPontosRequest, calcular_distancia_haversine
from .domains.clt import apurar_tratamento_mensal as get_tratamento_mes
from .domains.ptrp import AjusteRequest, DecisaoAjusteRequest, AcaoAjusteRequest, ReabrirCompetenciaRequest, AssinarEspelhoRequest
from .domains.fiscal import ExportarFolhaRequest

logger = logging.getLogger("kairos.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    connected = False
    for tentativa in range(1, 6):
        try:
            with engine.connect() as test_conn:
                if IS_POSTGRES:
                    test_conn.execute(text("SELECT pg_advisory_xact_lock(19842026);"))
                    test_conn.commit()
                connected = True
                break
        except Exception as e:
            logger.warning(f"Tentativa {tentativa}/5 de conexão com o banco falhou: {e}")
            time.sleep(1)
    if not connected:
        msg = "ERRO CRÍTICO: Falha ao conectar ao PostgreSQL. Inicie o container: docker compose up -d"
        logger.critical(msg)
        raise RuntimeError(msg)
    with engine.connect() as init_conn:
        if IS_POSTGRES:
            init_conn.execute(text("SELECT pg_advisory_xact_lock(19842026);"))
        init_db()
        if IS_POSTGRES:
            init_conn.commit()
    try:
        provisionar_admin_day_zero(
            initial_email=os.getenv("INITIAL_ADMIN_EMAIL"),
            repo=get_identidade_repo(),
            email_sender=get_email_sender(),
        )
    except Exception as exc:
        logger.error(f"Erro ao executar provisionamento Day-0 no lifespan: {exc}")
    yield
    engine.dispose()

app = FastAPI(
    title="Kairós - Sistema de Registro e Gestão de Ponto (Portaria 671 & LGPD RBAC — Clean Architecture)",
    lifespan=lifespan
)
default_origins = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000,http://localhost:3000,http://127.0.0.1:3000"
allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", default_origins).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers or None)

app.include_router(auth_lgpd.router)
app.include_router(rep_p.router)
app.include_router(ptrp.router)
app.include_router(fiscal.router)
app.include_router(migracao.router)

frontend_dist = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
if os.path.exists(frontend_dist):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        abs_file = os.path.abspath(os.path.join(frontend_dist, full_path))
        try:
            if (
                full_path
                and os.path.commonpath([frontend_dist, abs_file]) == frontend_dist
                and os.path.isfile(abs_file)
            ):
                return FileResponse(abs_file)
        except ValueError:
            pass
        return FileResponse(os.path.join(frontend_dist, "index.html"))
