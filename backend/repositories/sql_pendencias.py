"""Implementação SQL concreta de `PendenciasRepositoryPort` (Sprint 1 — TASK-088)."""
from typing import List, Optional

from ..database import get_connection


def _build_in_filter(column: str, ids: Optional[List[int]], params: List[object]) -> str:
    if ids is None:
        return ""
    if not ids:
        return " AND 1 = 0"
    placeholders = ", ".join(["?"] * len(ids))
    params.extend(ids)
    return f" AND {column} IN ({placeholders})"


class SqlPendenciasRepository:
    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            if role == "admin":
                c.execute(
                    "SELECT id, nome, cpf, matricula, cargo, departamento FROM colaboradores ORDER BY nome"
                )
            elif role == "gestor":
                c.execute(
                    "SELECT id, nome, cpf, matricula, cargo, departamento FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome",
                    (colaborador_id, colaborador_id),
                )
            else:
                c.execute(
                    "SELECT id, nome, cpf, matricula, cargo, departamento FROM colaboradores WHERE id = ?",
                    (colaborador_id,),
                )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def listar_ajustes_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            params: List[object] = []
            scope_sql = _build_in_filter("a.colaborador_id", liderados_ids, params)
            params.extend([limit, offset])
            c.execute(
                f"""
                SELECT
                    a.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo
                FROM ajustes a
                JOIN colaboradores c ON a.colaborador_id = c.id
                WHERE a.status = 'PENDENTE'
                  AND NOT EXISTS (SELECT 1 FROM detalhes_atestado da WHERE da.ajuste_id = a.id)
                  {scope_sql}
                ORDER BY a.id DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def listar_atestados_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            params: List[object] = []
            scope_sql = _build_in_filter("a.colaborador_id", liderados_ids, params)
            params.extend([limit, offset])
            c.execute(
                f"""
                SELECT
                    d.id AS atestado_id,
                    d.ajuste_id,
                    a.colaborador_id,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo,
                    d.data_inicio,
                    d.data_fim,
                    d.horas_abono,
                    d.cid,
                    d.nome_medico,
                    d.crm_medico,
                    d.arquivo_id,
                    a.justificativa,
                    a.status
                FROM detalhes_atestado d
                JOIN ajustes a ON d.ajuste_id = a.id
                JOIN colaboradores c ON a.colaborador_id = c.id
                WHERE a.status = 'PENDENTE'
                  {scope_sql}
                ORDER BY d.id DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def listar_inconsistencias_abertas(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            params: List[object] = []
            scope_sql = _build_in_filter("i.colaborador_id", liderados_ids, params)
            params.extend([limit, offset])
            c.execute(
                f"""
                SELECT
                    i.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo
                FROM inconsistencias_coleta i
                JOIN colaboradores c ON i.colaborador_id = c.id
                WHERE i.status = 'ABERTA'
                  {scope_sql}
                ORDER BY i.data DESC, i.id DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def listar_solicitacoes_escala_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            params: List[object] = []
            scope_sql = _build_in_filter("s.colaborador_id", liderados_ids, params)
            params.extend([limit, offset])
            c.execute(
                f"""
                SELECT
                    s.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo
                FROM solicitacoes_escala s
                JOIN colaboradores c ON s.colaborador_id = c.id
                WHERE s.status = 'PENDENTE'
                  {scope_sql}
                ORDER BY s.id DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def buscar_inconsistencia_por_id(self, inconsistencia_id: int) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM inconsistencias_coleta WHERE id = ?", (inconsistencia_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def resolver_inconsistencia(self, inconsistencia_id: int, resolvido_em: str) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE inconsistencias_coleta
                SET status = 'RESOLVIDA', resolvido_em = ?
                WHERE id = ?
                """,
                (resolvido_em, inconsistencia_id),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return self.buscar_inconsistencia_por_id(inconsistencia_id)

    def listar_ferias_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            params: List[object] = []
            scope_sql = _build_in_filter("s.colaborador_id", liderados_ids, params)
            params.extend([limit, offset])
            c.execute(
                f"""
                SELECT
                    s.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo
                FROM solicitacoes_ferias s
                JOIN colaboradores c ON s.colaborador_id = c.id
                WHERE s.status = 'PENDENTE_GESTOR'
                  {scope_sql}
                ORDER BY s.data_inicio ASC, s.id DESC
                LIMIT ? OFFSET ?
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()
