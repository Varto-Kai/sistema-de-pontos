"""
backend/routers/totens.py: Controlador REST para Gestão e Operações da Frota de Totens (ADR-007).
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Request, status

from ..core.ports import (
    TotensRepositoryPort,
    RepPRepositoryPort,
    ColaboradoresRepositoryPort,
    BiometriaFacialPort,
)
from ..domains.totens import (
    ParearTotemRequest,
    HeartbeatTotemRequest,
    TotemFallbackPinRequest,
    TotemReconhecerRegistrarRequest,
    TotemSincronizarRequest,
    parear_novo_totem_dominio,
    processar_heartbeat_totem_dominio,
    processar_fallback_pin_totem_dominio,
    processar_reconhecimento_e_registro_totem_dominio,
    sincronizar_batidas_offline_totem_dominio,
    listar_frota_totens_dominio,
    revogar_totem_dominio,
)
from .dependencies import (
    get_current_user,
    get_totens_repo,
    get_current_totem,
    get_rep_p_repo,
    get_colaboradores_repo,
    get_biometria_port,
    extract_client_ip,
)

router = APIRouter(tags=["Totens & Autoatendimento"])


@router.post("/api/totem/parear", status_code=status.HTTP_201_CREATED)
def parear_totem(
    req: ParearTotemRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: TotensRepositoryPort = Depends(get_totens_repo),
):
    return parear_novo_totem_dominio(
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/api/totem/heartbeat")
def heartbeat_totem(
    req: HeartbeatTotemRequest,
    request: Request,
    totem: dict = Depends(get_current_totem),
    repo: TotensRepositoryPort = Depends(get_totens_repo),
):
    return processar_heartbeat_totem_dominio(
        totem=totem,
        req=req,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/api/totem/fallback-pin")
def fallback_pin_totem(
    req: TotemFallbackPinRequest,
    totem: dict = Depends(get_current_totem),
    rep_p_repo: RepPRepositoryPort = Depends(get_rep_p_repo),
    colab_repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return processar_fallback_pin_totem_dominio(
        req=req,
        totem=totem,
        rep_p_repo=rep_p_repo,
        colab_repo=colab_repo,
    )


@router.post("/api/totem/reconhecer-e-registrar")
def reconhecer_e_registrar_totem(
    req: TotemReconhecerRegistrarRequest,
    totem: dict = Depends(get_current_totem),
    rep_p_repo: RepPRepositoryPort = Depends(get_rep_p_repo),
    colab_repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
    biometria_port: BiometriaFacialPort = Depends(get_biometria_port),
):
    return processar_reconhecimento_e_registro_totem_dominio(
        req=req,
        totem=totem,
        rep_p_repo=rep_p_repo,
        colab_repo=colab_repo,
        biometria_port=biometria_port,
    )


@router.post("/api/totem/sincronizar")
def sincronizar_totem(
    req: TotemSincronizarRequest,
    totem: dict = Depends(get_current_totem),
    rep_p_repo: RepPRepositoryPort = Depends(get_rep_p_repo),
    colab_repo: ColaboradoresRepositoryPort = Depends(get_colaboradores_repo),
):
    return sincronizar_batidas_offline_totem_dominio(
        req=req,
        totem=totem,
        rep_p_repo=rep_p_repo,
        colab_repo=colab_repo,
    )


@router.get("/api/admin/totens")
def listar_frota(
    empresa_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
    repo: TotensRepositoryPort = Depends(get_totens_repo),
):
    return listar_frota_totens_dominio(user=user, repo=repo, empresa_id=empresa_id)


@router.patch("/api/admin/totens/{totem_id}/revogar")
def revogar_totem(
    totem_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: TotensRepositoryPort = Depends(get_totens_repo),
):
    return revogar_totem_dominio(
        totem_id=totem_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
