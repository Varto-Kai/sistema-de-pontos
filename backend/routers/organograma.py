"""Controlador REST — Organograma e Hierarquia Multi-Nível (ADR-008 / TASK-123)."""
from fastapi import APIRouter, Depends
from ..database import get_connection
from .dependencies import get_current_user

router = APIRouter(prefix="/api/organograma", tags=["Organograma"])


@router.get("/estrutura")
def obter_estrutura_organograma(user: dict = Depends(get_current_user)):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, empresa_id, nome, codigo, cidade, estado, ativo FROM unidades WHERE ativo = 1 ORDER BY nome ASC;")
    unidades = [dict(r) for r in c.fetchall()]

    c.execute("""
        SELECT s.id, s.unidade_id, s.nome, s.codigo, s.gerente_colaborador_id, s.ativo, c.nome as gerente_nome
        FROM setores s
        LEFT JOIN colaboradores c ON c.id = s.gerente_colaborador_id
        WHERE s.ativo = 1
        ORDER BY s.nome ASC;
    """)
    setores = [dict(r) for r in c.fetchall()]

    c.execute("""
        SELECT e.id, e.setor_id, e.nome, e.codigo, e.supervisor_colaborador_id, e.ativo, c.nome as supervisor_nome
        FROM equipes e
        LEFT JOIN colaboradores c ON c.id = e.supervisor_colaborador_id
        WHERE e.ativo = 1
        ORDER BY e.nome ASC;
    """)
    equipes = [dict(r) for r in c.fetchall()]
    conn.close()

    return {
        "unidades": unidades,
        "setores": setores,
        "equipes": equipes,
    }
