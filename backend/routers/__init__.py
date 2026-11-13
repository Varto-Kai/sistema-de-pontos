# Controladores HTTP (FastAPI Routers) — Monólito Modular (ADR-002)
from . import auth_lgpd, rep_p, ptrp, fiscal, migracao, demo, escalas

__all__ = ["auth_lgpd", "rep_p", "ptrp", "fiscal", "migracao", "demo", "escalas"]

