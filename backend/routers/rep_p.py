from typing import Optional, List, Union
from fastapi import APIRouter, Depends
from ..domains.identidade import get_current_user
from ..domains.rep_p import (
    RegistroPontoRequest,
    SincronizarPontosRequest,
    registrar_ponto_online,
    sincronizar_pontos_offline,
    listar_marcacoes_dominio,
    obter_status_dia_dominio
)

router = APIRouter()


@router.post("/api/ponto/registrar")
def registrar_ponto(req: RegistroPontoRequest, user: dict = Depends(get_current_user)):
    return registrar_ponto_online(req, user)


@router.post("/api/ponto/sincronizar")
def sincronizar_ponto(
    payload: Union[SincronizarPontosRequest, List[RegistroPontoRequest]],
    user: dict = Depends(get_current_user)
):
    return sincronizar_pontos_offline(payload, user)


@router.get("/api/marcacoes")
def get_marcacoes(
    colaborador_id: Optional[int] = None,
    limite: int = 50,
    user: dict = Depends(get_current_user)
):
    return listar_marcacoes_dominio(colaborador_id, limite, user)


@router.get("/api/ponto/status-dia/{colaborador_id}")
def get_status_dia(colaborador_id: int, user: dict = Depends(get_current_user)):
    return obter_status_dia_dominio(colaborador_id, user)

