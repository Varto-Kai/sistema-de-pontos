# Controladores HTTP (FastAPI Routers) — Monólito Modular (ADR-002)
from . import (
    auth_lgpd,
    rep_p,
    ptrp,
    fiscal,
    demo,
    escalas,
    colaboradores,
    pendencias,
    assinaturas,
    ferias,
    documentos,
    admissoes,
    infraestrutura,
    totens,
    organograma,
)

ALL_ROUTERS = (
    auth_lgpd.router,
    colaboradores.router,
    organograma.router,
    totens.router,
    rep_p.router,
    ptrp.router,
    assinaturas.router,
    pendencias.router,
    ferias.router,
    documentos.router,
    admissoes.router,
    fiscal.router,
    demo.router,
    escalas.router,
    infraestrutura.router,
)

__all__ = [
    "auth_lgpd",
    "colaboradores",
    "rep_p",
    "ptrp",
    "assinaturas",
    "pendencias",
    "ferias",
    "documentos",
    "admissoes",
    "fiscal",
    "demo",
    "escalas",
    "ALL_ROUTERS",
]

