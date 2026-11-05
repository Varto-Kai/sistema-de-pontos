from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from ..domains.identidade import require_role
from ..domains.fiscal import (
    ExportarFolhaRequest,
    verificar_integridade_fiscal_dominio,
    gerar_afd_fiscal_dominio,
    gerar_aej_fiscal_dominio,
    executar_exportacao_folha_dominio,
    exportar_folha_legado_dominio
)

router = APIRouter()


@router.get("/api/fiscal/verificar-integridade")
def fiscal_verificar_integridade(user: dict = Depends(require_role(["admin", "gestor"]))):
    return verificar_integridade_fiscal_dominio()


@router.get("/api/fiscal/afd")
def fiscal_gerar_afd(
    request: Request,
    data_inicio: Optional[str] = Query(None, description="Data inicial no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data final no formato AAAA-MM-DD"),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return gerar_afd_fiscal_dominio(request, data_inicio, data_fim, user)


@router.get("/api/fiscal/aej")
def fiscal_gerar_aej(
    request: Request,
    mes_ano: Optional[str] = Query(None, description="Competência no formato AAAA-MM (ex: 2026-11)"),
    data_inicio: Optional[str] = Query(None, description="Data de início no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data de término no formato AAAA-MM-DD"),
    colaborador_id: Optional[int] = Query(None, description="Filtrar por colaborador específico"),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return gerar_aej_fiscal_dominio(request, mes_ano, data_inicio, data_fim, colaborador_id, user)


@router.get("/api/export/afd")
def exportar_afd(
    request: Request,
    data_inicio: Optional[str] = Query(None),
    data_fim: Optional[str] = Query(None),
    user: dict = Depends(require_role(["admin"]))
):
    return gerar_afd_fiscal_dominio(request, data_inicio, data_fim, user)


@router.post("/api/folha/exportar")
def post_folha_exportar(
    req: ExportarFolhaRequest,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return executar_exportacao_folha_dominio(req.empresa_id, req.mes_ano, req.previa, request, user)


@router.get("/api/folha/exportar")
def get_folha_exportar(
    request: Request,
    empresa_id: int = Query(1),
    mes_ano: str = Query(...),
    previa: bool = Query(False),
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return executar_exportacao_folha_dominio(empresa_id, mes_ano, previa, request, user)


@router.get("/api/export/folha/{mes_ano}")
def exportar_folha(
    mes_ano: str,
    user: dict = Depends(require_role(["admin", "gestor"]))
):
    return exportar_folha_legado_dominio(mes_ano, user)

