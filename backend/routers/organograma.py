"""Controlador REST — Organograma e Hierarquia Multi-Nível (ADR-008 / TASK-123)."""
from fastapi import APIRouter, Depends
from ..core.ports import OrganogramaRepositoryPort
from .dependencies import get_current_user, get_organograma_repo

router = APIRouter(prefix="/api/organograma", tags=["Organograma"])


@router.get("/estrutura")
def obter_estrutura_organograma(
    user: dict = Depends(get_current_user),
    repo: OrganogramaRepositoryPort = Depends(get_organograma_repo),
):
    """Retorna o organograma unificado da empresa (Unidades > Setores > Equipes)."""
    return repo.obter_estrutura_completa()
