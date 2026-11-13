"""Controlador REST — BFF da Central de Pendências (Sprint 1 — TASK-088)."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request

from ..core.events import EventStorePort
from ..core.ports import (
    AtestadosRepositoryPort,
    EscalasProjectionPort,
    FeriasRepositoryPort,
    PendenciasRepositoryPort,
    PtrpRepositoryPort,
)
from ..domains.pendencias import (
    ProcessarLotePendenciasRequest,
    aprovar_pendencias_em_lote_dominio,
    listar_pendencias_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_atestados_repo,
    get_current_user,
    get_escalas_projection_repo,
    get_event_store_repo,
    get_ferias_repo,
    get_pendencias_repo,
    get_ptrp_repo,
    require_role,
)

router = APIRouter(prefix="/api/pendencias", tags=["Central de Pendências"])


@router.get("")
def listar_pendencias(
    tipo: Optional[str] = Query(None),
    departamento: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
    repo: PendenciasRepositoryPort = Depends(get_pendencias_repo),
):
    return listar_pendencias_dominio(
        user=user,
        repo=repo,
        tipo=tipo,
        departamento=departamento,
        limit=limit,
        offset=offset,
    )


@router.post("/aprovar-lote")
def processar_lote_pendencias(
    req: ProcessarLotePendenciasRequest,
    request: Request,
    user: dict = Depends(require_role(["gestor", "admin"])),
    pendencias_repo: PendenciasRepositoryPort = Depends(get_pendencias_repo),
    ptrp_repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    atestados_repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
    escalas_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    ferias_repo: FeriasRepositoryPort = Depends(get_ferias_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return aprovar_pendencias_em_lote_dominio(
        req=req,
        user=user,
        pendencias_repo=pendencias_repo,
        ptrp_repo=ptrp_repo,
        atestados_repo=atestados_repo,
        escalas_repo=escalas_repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
        ferias_repo=ferias_repo,
    )
