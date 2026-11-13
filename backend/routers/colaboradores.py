"""Controlador REST — Gestão de Colaboradores e Ciclo Contratual (Sprint 1 — TASK-088)."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, status

from ..core.ports import ColaboradoresRepositoryPort, EmailSenderPort, IdentidadeRepositoryPort
from ..domains.colaboradores import (
    ColaboradorCreateRequest,
    ColaboradorStatusRequest,
    ColaboradorUpdateRequest,
    alterar_status_colaborador_dominio,
    atualizar_colaborador_dominio,
    criar_colaborador_dominio,
    detalhar_colaborador_dominio,
    listar_colaboradores_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_colaboradores_repo,
    get_current_user,
    get_email_sender,
    get_identidade_repo,
)

router = APIRouter(prefix="/api/colaboradores", tags=["Colaboradores"])


@router.get("")
def listar_colaboradores(
    status_filtro: Optional[str] = Query(None, alias="status"),
    departamento: Optional[str] = Query(None),
    busca: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return listar_colaboradores_dominio(
        user=user,
        repo=repo,
        status=status_filtro,
        departamento=departamento,
        busca=busca,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def criar_colaborador(
    req: ColaboradorCreateRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender),
):
    return criar_colaborador_dominio(
        req=req,
        user=user,
        repo=repo,
        identidade_repo=identidade_repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request),
    )


@router.get("/{colaborador_id}")
def detalhar_colaborador(
    colaborador_id: int,
    user: dict = Depends(get_current_user),
    repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return detalhar_colaborador_dominio(colaborador_id=colaborador_id, user=user, repo=repo)


@router.put("/{colaborador_id}")
def atualizar_colaborador(
    colaborador_id: int,
    req: ColaboradorUpdateRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return atualizar_colaborador_dominio(
        colaborador_id=colaborador_id,
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.patch("/{colaborador_id}/status")
def alterar_status_colaborador(
    colaborador_id: int,
    req: ColaboradorStatusRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return alterar_status_colaborador_dominio(
        colaborador_id=colaborador_id,
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
