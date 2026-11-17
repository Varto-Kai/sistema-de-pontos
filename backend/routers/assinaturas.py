"""Controlador REST — Assinatura Eletrônica, Contestação & Contra-Assinatura (Sprint 2 — TASK-089)."""
from typing import Optional
from fastapi import APIRouter, Body, Depends, Path, Request

from ..core.events import EventStorePort
from ..core.ports import AssinaturasRepositoryPort, CltRepositoryPort, EmailSenderPort
from ..domains.assinaturas import (
    ContestarEspelhoRequest,
    ContraAssinarLoteRequest,
    LembretesAssinaturaRequest,
    RetificarEspelhoRequest,
    contestar_espelho_dominio,
    contra_assinar_lote_dominio,
    enviar_lembretes_assinatura_dominio,
    painel_assinaturas_dominio,
    retificar_espelho_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_assinaturas_repo,
    get_clt_repo,
    get_current_user,
    get_email_sender,
    get_event_store_repo,
    require_role,
)

router = APIRouter(prefix="/api", tags=["Assinatura Eletrônica & Compliance"])


@router.post("/espelho/contestar")
def contestar_espelho(
    req: ContestarEspelhoRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: AssinaturasRepositoryPort = Depends(get_assinaturas_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return contestar_espelho_dominio(
        req=req,
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.post("/espelho/retificar")
def retificar_espelho(
    req: RetificarEspelhoRequest,
    request: Request,
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: AssinaturasRepositoryPort = Depends(get_assinaturas_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return retificar_espelho_dominio(
        req=req,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.get("/assinaturas/painel/{mes_ano}")
def painel_assinaturas(
    mes_ano: str = Path(..., pattern=r"^\d{4}-\d{2}$"),
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: AssinaturasRepositoryPort = Depends(get_assinaturas_repo),
):
    return painel_assinaturas_dominio(mes_ano=mes_ano, user=user, repo=repo)


@router.post("/assinaturas/gestor/contra-assinar-lote")
def contra_assinar_lote(
    req: ContraAssinarLoteRequest,
    request: Request,
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: AssinaturasRepositoryPort = Depends(get_assinaturas_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return contra_assinar_lote_dominio(
        req=req,
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )


@router.post("/assinaturas/lembretes/{mes_ano}")
def enviar_lembretes_assinatura(
    request: Request,
    mes_ano: str = Path(..., pattern=r"^\d{4}-\d{2}$"),
    req: Optional[LembretesAssinaturaRequest] = Body(default=None),
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: AssinaturasRepositoryPort = Depends(get_assinaturas_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return enviar_lembretes_assinatura_dominio(
        mes_ano=mes_ano,
        user=user,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request),
        colaborador_ids=req.colaborador_ids if req else None,
    )
