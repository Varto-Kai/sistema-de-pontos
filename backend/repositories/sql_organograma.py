"""Repositório SQL para Organograma e Hierarquia Multi-Nível (ADR-008 / TASK-123)."""
from typing import Dict, List
from ..core.ports import OrganogramaRepositoryPort
from ..database import get_connection


class SqlOrganogramaRepository(OrganogramaRepositoryPort):
    def obter_estrutura_completa(self) -> dict:
        conn = get_connection()
        try:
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

            return {
                "unidades": unidades,
                "setores": setores,
                "equipes": equipes,
            }
        finally:
            conn.close()
