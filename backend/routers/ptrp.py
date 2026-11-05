from typing import Optional
from fastapi import APIRouter, Depends, Request
from ..core.ports import PtrpRepositoryPort, CltRepositoryPort
from ..domains.clt import apurar_tratamento_mensal
from ..domains.ptrp import (
    AjusteRequest,
    DecisaoAjusteRequest,
    AcaoAjusteRequest,
    ReabrirCompetenciaRequest,
    AssinarEspelhoRequest,
    criar_ajuste_dominio,
    listar_ajustes_dominio,
    detalhar_ajuste_dominio,
    processar_decisao_ajuste,
    obter_dashboard_gestor_dominio,
    fechar_competencia_dominio,
    reabrir_competencia_dominio,
    consultar_competencia_dominio,
    assinar_espelho_dominio,
)
from .dependencies import (
    get_current_user,
    require_role,
    get_ptrp_repo,
    get_clt_repo,
    extract_client_ip,
)

router = APIRouter()


@router.get("/api/tratamento/{colaborador_id}/{mes_ano}")
def get_tratamento_mes(
    colaborador_id: int,
    mes_ano: str,
    user: dict = Depends(get_current_user),
    repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return apurar_tratamento_mensal(
        colaborador_id=colaborador_id,
        mes_ano=mes_ano,
        user=user,
        repo=repo
    )


@router.post("/api/ajustes")
def criar_ajuste(
    req: AjusteRequest,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return criar_ajuste_dominio(req=req, user=user, repo=repo)


@router.get("/api/ajustes")
def listar_ajustes(
    colaborador_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return listar_ajustes_dominio(colaborador_id=colaborador_id, user=user, repo=repo)


@router.get("/api/ajustes/{ajuste_id}")
def detalhar_ajuste(
    ajuste_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return detalhar_ajuste_dominio(
        ajuste_id=ajuste_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )


@router.post("/api/ajustes/{ajuste_id}/acao")
def responder_ajuste(
    ajuste_id: int,
    req: AcaoAjusteRequest,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao=req.acao,
        justificativa_decisao=req.justificativa or req.motivo,
        user=user,
        repo=repo
    )


@router.post("/api/ajustes/{ajuste_id}/aprovar")
def aprovar_ajuste(
    ajuste_id: int,
    req: Optional[DecisaoAjusteRequest] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    just_decisao = (req.justificativa or req.motivo) if req else None
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao="APROVADO",
        justificativa_decisao=just_decisao,
        user=user,
        repo=repo
    )


@router.post("/api/ajustes/{ajuste_id}/rejeitar")
def rejeitar_ajuste(
    ajuste_id: int,
    req: Optional[DecisaoAjusteRequest] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    just_decisao = (req.justificativa or req.motivo) if req else None
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao="REJEITADO",
        justificativa_decisao=just_decisao,
        user=user,
        repo=repo
    )


@router.get("/api/gestor/dashboard-summary")
def get_gestor_dashboard_summary(
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return obter_dashboard_gestor_dominio(user=user, repo=repo)


@router.post("/api/competencias/{mes_ano}/fechar")
def fechar_competencia(
    mes_ano: str,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return fechar_competencia_dominio(
        mes_ano=mes_ano,
        user=user,
        repo=repo,
        clt_repo=clt_repo
    )


@router.post("/api/competencias/{mes_ano}/reabrir")
def reabrir_competencia(
    mes_ano: str,
    req: Optional[ReabrirCompetenciaRequest] = None,
    user: dict = Depends(require_role(["admin"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return reabrir_competencia_dominio(mes_ano=mes_ano, req=req, user=user, repo=repo)


@router.get("/api/competencias/{mes_ano}")
def consultar_competencia(
    mes_ano: str,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return consultar_competencia_dominio(mes_ano=mes_ano, repo=repo)


@router.post("/api/espelho/assinar")
def assinar_espelho(
    req: AssinarEspelhoRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return assinar_espelho_dominio(
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
