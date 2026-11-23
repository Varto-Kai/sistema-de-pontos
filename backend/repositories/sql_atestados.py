"""Implementação SQL concreta de `AtestadosRepositoryPort` (Sprint 1 — TASK-088)."""
from datetime import datetime
from typing import List, Optional

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlAtestadosRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        self._conn = conn
        self._in_tx = False


    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            return buscar_colaborador_por_id_sql(conn, colaborador_id)
        finally:
            if should_close:
                conn.close()

    def inserir_documento_prontuario(self, doc: dict) -> int:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO documentos_prontuario (
                    empresa_id, colaborador_id, categoria, titulo,
                    arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes,
                    hash_sha256, visivel_colaborador, criado_por_usuario_id, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc.get("empresa_id", 1),
                    doc.get("colaborador_id"),
                    doc["categoria"],
                    doc["titulo"],
                    doc["arquivo_caminho"],
                    doc["arquivo_nome"],
                    doc["arquivo_mime"],
                    doc["arquivo_bytes"],
                    doc["hash_sha256"],
                    doc.get("visivel_colaborador", 0),
                    doc.get("criado_por_usuario_id"),
                    doc["criado_em"],
                ),
            )
            doc_id = int(c.lastrowid or 0)
            if _own:
                conn.commit()
            return doc_id
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()

    def buscar_documento_prontuario(self, doc_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM documentos_prontuario WHERE id = ?", (doc_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def inserir_ajuste_atestado(self, dados_ajuste: dict, detalhes_atestado: dict) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO ajustes (
                    colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                    justificativa, motivo_legal, anexo_nome, status
                ) VALUES (?, ?, ?, 'ABONO_ATESTADO', ?, ?, ?, ?)
                """,
                (
                    dados_ajuste["colaborador_id"],
                    dados_ajuste["data_ajuste"],
                    dados_ajuste.get("hora_ajuste") or "00:00",
                    dados_ajuste["justificativa"],
                    dados_ajuste["motivo_legal"],
                    detalhes_atestado.get("anexo_nome"),
                    dados_ajuste.get("status", "PENDENTE"),
                ),
            )
            ajuste_id = int(c.lastrowid or 0)

            c.execute(
                """
                INSERT INTO detalhes_atestado (
                    ajuste_id, data_inicio, data_fim, horas_abono,
                    cid, nome_medico, crm_medico, arquivo_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ajuste_id,
                    detalhes_atestado["data_inicio"],
                    detalhes_atestado["data_fim"],
                    detalhes_atestado.get("horas_abono", 0),
                    detalhes_atestado.get("cid"),
                    detalhes_atestado.get("nome_medico"),
                    detalhes_atestado.get("crm_medico"),
                    detalhes_atestado.get("arquivo_id"),
                ),
            )
            atestado_id = int(c.lastrowid or 0)
            if _own:
                conn.commit()
            return {"id": atestado_id, "atestado_id": atestado_id, "ajuste_id": ajuste_id}
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()

    def buscar_atestado_por_id(self, atestado_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT
                    d.id,
                    d.id AS atestado_id,
                    d.ajuste_id,
                    a.colaborador_id,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.gestor_id,
                    c.departamento,
                    c.cargo,
                    d.data_inicio,
                    d.data_fim,
                    d.horas_abono,
                    d.cid,
                    d.nome_medico,
                    d.crm_medico,
                    d.arquivo_id,
                    doc.arquivo_caminho,
                    doc.arquivo_nome,
                    doc.arquivo_mime,
                    doc.arquivo_bytes,
                    doc.hash_sha256,
                    a.status,
                    a.justificativa,
                    a.motivo_legal,
                    a.aprovado_por,
                    a.justificativa_decisao,
                    a.data_aprovacao
                FROM detalhes_atestado d
                JOIN ajustes a ON d.ajuste_id = a.id
                JOIN colaboradores c ON a.colaborador_id = c.id
                LEFT JOIN documentos_prontuario doc ON d.arquivo_id = doc.id
                WHERE d.id = ?
                """,
                (atestado_id,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def listar_atestados_colaborador(self, colaborador_id: int) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT
                    d.id,
                    d.id AS atestado_id,
                    d.ajuste_id,
                    a.colaborador_id,
                    c.nome AS colaborador_nome,
                    d.data_inicio,
                    d.data_fim,
                    d.horas_abono,
                    d.cid,
                    d.nome_medico,
                    d.crm_medico,
                    d.arquivo_id,
                    doc.arquivo_nome,
                    doc.arquivo_mime,
                    a.status,
                    a.justificativa,
                    a.aprovado_por,
                    a.justificativa_decisao,
                    a.data_aprovacao
                FROM detalhes_atestado d
                JOIN ajustes a ON d.ajuste_id = a.id
                JOIN colaboradores c ON a.colaborador_id = c.id
                LEFT JOIN documentos_prontuario doc ON d.arquivo_id = doc.id
                WHERE a.colaborador_id = ?
                ORDER BY d.id DESC
                """,
                (colaborador_id,),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def atualizar_status_atestado(
        self,
        ajuste_id: int,
        status: str,
        aprovado_por: str,
        aprovador_usuario_id: int,
        justificativa_decisao: str,
        data_aprovacao: str,
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE ajustes
                SET status = ?,
                    aprovado_por = ?,
                    aprovador_usuario_id = ?,
                    justificativa_decisao = ?,
                    data_aprovacao = ?
                WHERE id = ?
                """,
                (
                    status,
                    aprovado_por,
                    aprovador_usuario_id,
                    justificativa_decisao,
                    data_aprovacao,
                    ajuste_id,
                ),
            )
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()

    def registrar_auditoria_lgpd(
        self,
        usuario_id: Optional[int],
        acao: str,
        tipo_recurso: str,
        recurso_id: Optional[str] = None,
        detalhes: Optional[str] = None,
        ip_origem: str = "127.0.0.1",
    ) -> None:
        with self._session(write=True) as (conn, _):
            registrar_auditoria_lgpd_sql(
                conn=conn,
                usuario_id=usuario_id,
                acao=acao,
                tipo_recurso=tipo_recurso,
                recurso_id=recurso_id,
                detalhes=detalhes,
                ip_origem=ip_origem,
            )
