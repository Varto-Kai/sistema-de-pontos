"""
Controlador HTTP FastAPI para o Módulo de Escalas Operacionais & Troca de Plantões (TASK-085 / TASK-094).
Em conformidade com a CLT, Portaria MTP nº 671/2021, ADR-006 (Event Sourcing & CQRS) e AGENTS.md.
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from ..core.events import EventStorePort
from ..core.ports import EscalasProjectionPort, IdentidadeRepositoryPort
from ..domains.escalas import (
    TEXTOS_LEGAIS,
    alocar_plantao_emergencial_dominio,
    buscar_substitutos_elegiveis_dominio,
    homologar_solicitacao_escala_dominio,
    obter_heatmap_mensal_dominio,
    submeter_solicitacao_escala_dominio,
)
from .dependencies import (
    get_current_user,
    get_escalas_projection_repo,
    get_event_store_repo,
    get_identidade_repo,
    require_role,
)

logger = logging.getLogger("kairos.escalas")
router = APIRouter(prefix="/api/escalas", tags=["Escalas e Plantões"])


# ==============================================================================
# Modelos Pydantic de Entrada / Saída
# ==============================================================================

class SubmeterSolicitacaoRequest(BaseModel):
    colaborador_id: int
    data_original: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_id: int
    tipo_solicitacao: str = Field("PERMUTA", pattern=r"^(FOLGA|PERMUTA|DISPENSA)$")
    motivo: Optional[str] = None
    antecedencia_horas: Optional[int] = 48


class HomologarSolicitacaoRequest(BaseModel):
    status: str = Field(..., pattern=r"^(APROVADA|RECUSADA)$")
    substituto_id: Optional[int] = None
    data_folga_compensatoria: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_folga_id: Optional[int] = None
    justificativa_supervisor: Optional[str] = None
    expected_version: int = 1


class AlocarEmergenciaRequest(BaseModel):
    colaborador_id: int
    data: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_id: int
    motivo: str = Field(..., min_length=3)
    data_folga_compensatoria: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_folga_id: Optional[int] = None


# ==============================================================================
# Endpoints HTTP (Despachadores Enxutos de Domínio)
# ==============================================================================

@router.get("/turnos")
def listar_turnos(
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """Lista todos os turnos de trabalho ativos do provedor."""
    return proj_repo.obter_turnos(empresa_id=user.get("empresa_id"))


@router.get("/textos-legais")
def obter_textos_legais(
    user: dict = Depends(get_current_user),
):
    """Retorna a base de conhecimento de leis (CLT / TST) para renderização de tooltips no frontend."""
    return TEXTOS_LEGAIS


@router.get("/heatmap")
def obter_heatmap_mensal(
    mes_ano: str = Query(..., pattern=r"^\d{4}-\d{2}$", description="Formato YYYY-MM"),
    turno_id: Optional[int] = Query(None, description="Filtro opcional por turno"),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """Retorna a matriz diária de alocação de plantões do mês (Heatmap Operacional)."""
    return obter_heatmap_mensal_dominio(
        mes_ano=mes_ano,
        empresa_id=user.get("empresa_id"),
        turno_id=turno_id,
        proj_repo=proj_repo,
    )


@router.get("/substitutos-elegiveis")
def buscar_substitutos_elegiveis(
    colaborador_solicitante_id: int = Query(...),
    data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    turno_id: int = Query(...),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
):
    """
    Avalia e ranqueia todos os colaboradores ativos como substitutos para a data e turno,
    executando as validações legais estritas (Art. 386 CLT, Lei 10.101/2000, OJ 410 SDI-1 TST, Art. 66 CLT).
    """
    return buscar_substitutos_elegiveis_dominio(
        colaborador_solicitante_id=colaborador_solicitante_id,
        data=data,
        turno_id=turno_id,
        empresa_id=user.get("empresa_id"),
        proj_repo=proj_repo,
        identidade_repo=identidade_repo,
    )


@router.post("/solicitacoes", status_code=status.HTTP_201_CREATED)
def submeter_solicitacao(
    req: SubmeterSolicitacaoRequest,
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    """Submete uma solicitação de permuta ou folga operacional."""
    return submeter_solicitacao_escala_dominio(
        colaborador_id=req.colaborador_id,
        tipo_solicitacao=req.tipo_solicitacao,
        data_original=req.data_original,
        turno_id=req.turno_id,
        motivo=req.motivo,
        antecedencia_horas=req.antecedencia_horas,
        user=user,
        proj_repo=proj_repo,
        event_store=event_store,
    )


@router.get("/solicitacoes")
def listar_solicitacoes(
    colaborador_id: Optional[int] = Query(None),
    status_filtro: Optional[str] = Query(None, alias="status"),
    empresa_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """Lista as solicitações de escala registradas."""
    cid = colaborador_id
    if user.get("role") == "colaborador":
        cid = user.get("colaborador_id")

    return proj_repo.obter_solicitacoes(
        colaborador_id=cid,
        status=status_filtro,
        empresa_id=empresa_id,
    )


@router.post("/solicitacoes/{solicitacao_id}/homologar")
def homologar_solicitacao(
    solicitacao_id: int,
    req: HomologarSolicitacaoRequest,
    user: dict = Depends(require_role(["gestor", "admin"])),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    """
    Homologação ou Recusa de solicitação pelo supervisor.
    Aplica Concorrência Otimista (OCC): se a versão divergir, emite HTTP 409 Conflict.
    """
    return homologar_solicitacao_escala_dominio(
        solicitacao_id=solicitacao_id,
        status=req.status,
        aprovador_usuario_id=user["id"],
        expected_version=req.expected_version,
        proj_repo=proj_repo,
        event_store=event_store,
        substituto_id=req.substituto_id,
        data_folga_compensatoria=req.data_folga_compensatoria,
        turno_folga_id=req.turno_folga_id,
        justificativa_supervisor=req.justificativa_supervisor,
    )


@router.post("/emergencia/alocar")
def alocar_plantao_emergencial(
    req: AlocarEmergenciaRequest,
    user: dict = Depends(require_role(["gestor", "admin"])),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    """
    Alocação emergencial de plantão para cobrir buraco de quórum ou incidente de rede no ISP.
    Emite PlantaoEmergencialAlocado e agenda folga compensatória determinística.
    """
    return alocar_plantao_emergencial_dominio(
        colaborador_id=req.colaborador_id,
        data=req.data,
        turno_id=req.turno_id,
        motivo=req.motivo,
        data_folga_compensatoria=req.data_folga_compensatoria,
        turno_folga_id=req.turno_folga_id,
        proj_repo=proj_repo,
        event_store=event_store,
    )
