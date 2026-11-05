from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, Response
from ..core.ports import FiscalRepositoryPort, CltRepositoryPort
from ..domains.fiscal import (
    ExportarFolhaRequest,
    verificar_integridade_fiscal_dominio,
    gerar_afd_fiscal_dominio,
    gerar_aej_fiscal_dominio,
    executar_exportacao_folha_dominio,
    exportar_folha_legado_dominio,
)
from .dependencies import (
    require_role,
    get_fiscal_repo,
    get_clt_repo,
    extract_client_ip,
)

router = APIRouter()


@router.get("/api/fiscal/verificar-integridade")
def fiscal_verificar_integridade(
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo)
):
    return verificar_integridade_fiscal_dominio(repo=repo)


@router.get("/api/fiscal/afd")
def fiscal_gerar_afd(
    request: Request,
    data_inicio: Optional[str] = Query(None, description="Data inicial no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data final no formato AAAA-MM-DD"),
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo)
):
    res = gerar_afd_fiscal_dominio(
        data_inicio=data_inicio,
        data_fim=data_fim,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
    return Response(
        content=res["conteudo"],
        media_type=res["media_type"],
        headers={"Content-Disposition": f"attachment; filename={res['filename']}"}
    )


@router.get("/api/fiscal/aej")
def fiscal_gerar_aej(
    request: Request,
    mes_ano: Optional[str] = Query(None, description="Competência no formato AAAA-MM (ex: 2026-11)"),
    data_inicio: Optional[str] = Query(None, description="Data de início no formato AAAA-MM-DD"),
    data_fim: Optional[str] = Query(None, description="Data de término no formato AAAA-MM-DD"),
    colaborador_id: Optional[int] = Query(None, description="Filtrar por colaborador específico"),
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return gerar_aej_fiscal_dominio(
        mes_ano=mes_ano,
        data_inicio=data_inicio,
        data_fim=data_fim,
        colaborador_id=colaborador_id,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/export/afd")
def exportar_afd(
    request: Request,
    data_inicio: Optional[str] = Query(None),
    data_fim: Optional[str] = Query(None),
    user: dict = Depends(require_role(["admin"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo)
):
    res = gerar_afd_fiscal_dominio(
        data_inicio=data_inicio,
        data_fim=data_fim,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
    return Response(
        content=res["conteudo"],
        media_type=res["media_type"],
        headers={"Content-Disposition": f"attachment; filename={res['filename']}"}
    )


@router.post("/api/folha/exportar")
def post_folha_exportar(
    req: ExportarFolhaRequest,
    request: Request,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return executar_exportacao_folha_dominio(
        empresa_id=req.empresa_id,
        mes_ano=req.mes_ano,
        previa=req.previa,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/folha/exportar")
def get_folha_exportar(
    request: Request,
    empresa_id: int = Query(1),
    mes_ano: str = Query(...),
    previa: bool = Query(False),
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return executar_exportacao_folha_dominio(
        empresa_id=empresa_id,
        mes_ano=mes_ano,
        previa=previa,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/export/folha/{mes_ano}")
def exportar_folha(
    mes_ano: str,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: FiscalRepositoryPort = Depends(get_fiscal_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return exportar_folha_legado_dominio(
        mes_ano=mes_ano,
        user=user,
        repo=repo,
        clt_repo=clt_repo
    )
