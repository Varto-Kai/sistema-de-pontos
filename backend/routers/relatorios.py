"""Controlador REST — Hub de Relatórios Gerenciais do DP (FEAT-11 / TASK-126)."""
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request, Response

from ..core.ports import RelatoriosRepositoryPort
from ..domains.relatorios_gerenciais import (
    VALID_REPORT_TYPES,
    exportar_relatorio_dominio,
)
from .dependencies import (
    extract_client_ip,
    get_current_user,
    get_relatorios_repo,
    require_role,
)

router = APIRouter(prefix="/api/relatorios", tags=["Relatórios Gerenciais DP"])


@router.get("/tipos")
def listar_tipos_relatorios(
    user: dict = Depends(get_current_user),
):
    """Retorna os tipos de relatórios gerenciais disponíveis para exportação."""
    return [
        {
            "id": k,
            "titulo": v,
            "descricao": f"Relatório analítico consolidado de {v.lower()}.",
        }
        for k, v in VALID_REPORT_TYPES.items()
    ]


@router.get("/exportar")
def exportar_relatorio(
    request: Request,
    tipo: str = Query(..., description="Tipo do relatório"),
    formato: str = Query("xlsx", description="xlsx ou csv"),
    competencia: Optional[str] = Query(None, description="Formato YYYY-MM"),
    unidade_id: Optional[int] = Query(None, description="Filtro opcional de unidade"),
    setor_id: Optional[int] = Query(None, description="Filtro opcional de setor"),
    user: dict = Depends(require_role(["admin", "rh", "gestor", "colaborador"])),
    repo: RelatoriosRepositoryPort = Depends(get_relatorios_repo),
):
    """Exporta relatório gerencial formatado em planilha Excel (XLSX) ou CSV brasileiro."""
    content, media_type, filename = exportar_relatorio_dominio(
        user=user,
        tipo=tipo,
        repo=repo,
        formato=formato,
        competencia=competencia,
        unidade_id=unidade_id,
        setor_id=setor_id,
        client_ip=extract_client_ip(request),
    )

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
