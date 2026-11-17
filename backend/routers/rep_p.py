from typing import Optional, List, Union
from fastapi import APIRouter, Depends
from ..core.ports import RepPRepositoryPort
from ..domains.rep_p import (
    RegistroPontoRequest,
    EmitirCredencialOfflineRequest,
    BatidaOfflineRequest,
    SincronizarPontosRequest,
    registrar_ponto_online,
    emitir_credencial_offline,
    sincronizar_pontos_offline,
    listar_marcacoes_dominio,
    obter_comprovante_visual_dominio,
    obter_status_dia_dominio,
)
from .dependencies import get_current_user, get_rep_p_repo

router = APIRouter()


@router.post("/api/ponto/credencial-offline")
def emitir_credencial(
    req: EmitirCredencialOfflineRequest,
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return emitir_credencial_offline(req=req, user=user, repo=repo)


@router.post("/api/ponto/registrar")
def registrar_ponto(
    req: RegistroPontoRequest,
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return registrar_ponto_online(req=req, user=user, repo=repo)


@router.post("/api/ponto/sincronizar")
def sincronizar_ponto(
    payload: Union[SincronizarPontosRequest, List[Union[BatidaOfflineRequest, RegistroPontoRequest]]],
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return sincronizar_pontos_offline(payload=payload, user=user, repo=repo)


@router.get("/api/marcacoes")
def get_marcacoes(
    colaborador_id: Optional[int] = None,
    limite: int = 50,
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return listar_marcacoes_dominio(
        colaborador_id=colaborador_id,
        limite=limite,
        user=user,
        repo=repo
    )


@router.get("/api/marcacoes/{marcacao_id}/comprovante-visual")
def get_comprovante_visual(
    marcacao_id: int,
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return obter_comprovante_visual_dominio(
        marcacao_id=marcacao_id,
        user=user,
        repo=repo
    )


@router.get("/api/ponto/status-dia/{colaborador_id}")
def get_status_dia(
    colaborador_id: int,
    user: dict = Depends(get_current_user),
    repo: RepPRepositoryPort = Depends(get_rep_p_repo)
):
    return obter_status_dia_dominio(colaborador_id=colaborador_id, user=user, repo=repo)
