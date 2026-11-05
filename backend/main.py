import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .database import init_db
from .routers import auth_lgpd, rep_p, ptrp, fiscal

# Re-export de símbolos de domínio para retrocompatibilidade de imports diretos
from .domains.identidade import get_current_user, require_role, LoginRequest, ConsentimentoLGPDRequest
from .domains.rep_p import RegistroPontoRequest, SincronizarPontosRequest, calcular_distancia_haversine
from .domains.clt import apurar_tratamento_mensal as get_tratamento_mes
from .domains.ptrp import AjusteRequest, DecisaoAjusteRequest, AcaoAjusteRequest, ReabrirCompetenciaRequest, AssinarEspelhoRequest
from .domains.fiscal import ExportarFolhaRequest

app = FastAPI(
    title="Kairós - Sistema de Registro e Gestão de Ponto (Portaria 671 & LGPD RBAC — Monólito Modular)"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inicializar banco de dados (PostgreSQL 18 via SQLAlchemy / SQLite)
init_db()

# Registrar Controladores do Monólito Modular (ADR-002)
app.include_router(auth_lgpd.router)
app.include_router(rep_p.router)
app.include_router(ptrp.router)
app.include_router(fiscal.router)

# Servir Frontend Estático
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
