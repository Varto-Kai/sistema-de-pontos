"""Controlador REST — Gestão de Férias CLT (Sprint 3 — TASK-090)."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request

from ..core.events import EventStorePort
from ..core.ports import FeriasRepositoryPort, EmailSenderPort
from ..domains.ferias import (
    DecidirFeriasRequest,
    SolicitarFeriasRequest,
    decidir_ferias_dominio,
    listar_ferias_dominio,
    obter_saldo_ferias_dominio,
    solicitar_ferias_dominio,
    executar_regua_notificacoes_ferias_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_current_user,
    get_event_store_repo,
    get_ferias_repo,
    get_email_sender,
    require_role,
)

router = APIRouter(prefix="/api/ferias", tags=["Gestão de Férias CLT"])


@router.get("/saldo")
def obter_saldo_ferias(
    colaborador_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
):
    return obter_saldo_ferias_dominio(colaborador_id=colaborador_id, user=user, repo=repo)


@router.get("/solicitacoes")
def listar_solicitacoes_ferias(
    colaborador_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
):
    return listar_ferias_dominio(
        user=user,
        repo=repo,
        colaborador_id=colaborador_id,
        status=status,
    )


@router.post("/solicitacoes", status_code=201)
def solicitar_ferias(
    req: SolicitarFeriasRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return solicitar_ferias_dominio(
        req=req,
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.post("/notificacoes/executar-regua")
def disparar_regua_ferias(
    user: dict = Depends(require_role(["admin", "rh"])),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return executar_regua_notificacoes_ferias_dominio(
        email_sender=email_sender,
        repo=repo,
    )


@router.post("/solicitacoes/{solicitacao_id}/decidir")
def decidir_solicitacao_ferias(
    solicitacao_id: int,
    req: DecidirFeriasRequest,
    request: Request,
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return decidir_ferias_dominio(
        solicitacao_id=solicitacao_id,
        req=req,
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.post("/notificacoes/executar-regua")
def disparar_regua_ferias(
    user: dict = Depends(require_role(["admin", "rh"])),
    repo: FeriasRepositoryPort = Depends(get_ferias_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return executar_regua_notificacoes_ferias_dominio(
        email_sender=email_sender,
        repo=repo,
    )
