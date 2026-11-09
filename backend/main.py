import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .core.exceptions import DomainError
from .database import init_db
from .routers import auth_lgpd, rep_p, ptrp, fiscal
from .routers.dependencies import get_current_user, require_role

# Re-export de símbolos de domínio para retrocompatibilidade de imports diretos
from .domains.identidade import LoginRequest, ConsentimentoLGPDRequest
from .domains.rep_p import RegistroPontoRequest, SincronizarPontosRequest, calcular_distancia_haversine
from .domains.clt import apurar_tratamento_mensal as get_tratamento_mes
from .domains.ptrp import AjusteRequest, DecisaoAjusteRequest, AcaoAjusteRequest, ReabrirCompetenciaRequest, AssinarEspelhoRequest
from .domains.fiscal import ExportarFolhaRequest

app = FastAPI(
    title="Kairós - Sistema de Registro e Gestão de Ponto (Portaria 671 & LGPD RBAC — Clean Architecture)"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    """Traduz exceções puras da camada de Domínio/Use Cases (`DomainError`) em respostas HTTP."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers or None
    )


# Inicializar banco de dados (PostgreSQL 18 via SQLAlchemy / SQLite)
init_db()

# Registrar Controladores da Camada Interface Adapters (ADR-002 & ADR-003)
app.include_router(auth_lgpd.router)
app.include_router(rep_p.router)
app.include_router(ptrp.router)
app.include_router(fiscal.router)

# Servir Frontend Estático (Camada Frameworks & Drivers - ADR-001)
# Prioriza frontend/dist (compilação otimizada Vite/React); fallback para frontend
frontend_dist = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
static_dir = frontend_dist if os.path.exists(frontend_dist) else frontend_dir

if os.path.exists(static_dir):
    # Interceptador 404 para rotas SPA (Single Page Application) do React Router
    @app.exception_handler(404)
    async def spa_404_handler(request: Request, exc: StarletteHTTPException):
        if not request.url.path.startswith("/api"):
            index_file = os.path.join(static_dir, "index.html")
            if os.path.exists(index_file):
                return FileResponse(index_file)
        return JSONResponse(status_code=404, content={"detail": "Not Found"})

    app.mount("/", StaticFiles(directory=static_dir, html=True), name="frontend")
