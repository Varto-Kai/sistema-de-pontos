"""Implementação SQL concreta de `PendenciasRepositoryPort` (Sprint 1 — TASK-088 / ADR-008)."""
from typing import Any, List, Optional

from sqlalchemy import bindparam, text

from .base import SqlRepositoryBase
from .shared_queries import listar_liderados_gestor_sql


class SqlPendenciasRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            return listar_liderados_gestor_sql(conn, role, colaborador_id)

    def _executar_listagem_filtrada(
        self,
        base_sql: str,
        column: str,
        liderados_ids: Optional[List[int]],
        limit: int,
        offset: int,
    ) -> List[dict]:
        if liderados_ids is not None and not liderados_ids:
            return []

        params: dict[str, Any] = {"limit": limit, "offset": offset}
        scope_sql = ""
        if liderados_ids is not None:
            scope_sql = f" AND {column} IN :liderados_ids"
            params["liderados_ids"] = list(liderados_ids)

        stmt = text(base_sql.format(scope_sql=scope_sql))
        if liderados_ids is not None:
            stmt = stmt.bindparams(bindparam("liderados_ids", expanding=True))

        with self._session(write=False) as (conn, _):
            return [dict(r) for r in conn.execute(stmt, params).mappings().all()]

    def listar_ajustes_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        return self._executar_listagem_filtrada(
            base_sql="""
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
                LIMIT :limit OFFSET :offset
            """,
            column="a.colaborador_id",
            liderados_ids=liderados_ids,
            limit=limit,
            offset=offset,
        )

    def listar_atestados_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        return self._executar_listagem_filtrada(
            base_sql="""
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
                LIMIT :limit OFFSET :offset
            """,
            column="a.colaborador_id",
            liderados_ids=liderados_ids,
            limit=limit,
            offset=offset,
        )

    def listar_inconsistencias_abertas(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        return self._executar_listagem_filtrada(
            base_sql="""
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
                LIMIT :limit OFFSET :offset
            """,
            column="i.colaborador_id",
            liderados_ids=liderados_ids,
            limit=limit,
            offset=offset,
        )

    def listar_solicitacoes_escala_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        return self._executar_listagem_filtrada(
            base_sql="""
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
                LIMIT :limit OFFSET :offset
            """,
            column="s.colaborador_id",
            liderados_ids=liderados_ids,
            limit=limit,
            offset=offset,
        )

    def buscar_inconsistencia_por_id(self, inconsistencia_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM inconsistencias_coleta WHERE id = :inconsistencia_id"),
                {"inconsistencia_id": inconsistencia_id},
            ).mappings().first()
            return dict(row) if row else None

    def resolver_inconsistencia(self, inconsistencia_id: int, resolvido_em: str) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE inconsistencias_coleta
                    SET status = 'RESOLVIDA', resolvido_em = :resolvido_em
                    WHERE id = :inconsistencia_id
                """),
                {"resolvido_em": resolvido_em, "inconsistencia_id": inconsistencia_id},
            )
        return self.buscar_inconsistencia_por_id(inconsistencia_id)

    def listar_ferias_pendentes(
        self, liderados_ids: Optional[List[int]] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        return self._executar_listagem_filtrada(
            base_sql="""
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
                LIMIT :limit OFFSET :offset
            """,
            column="s.colaborador_id",
            liderados_ids=liderados_ids,
            limit=limit,
            offset=offset,
        )
