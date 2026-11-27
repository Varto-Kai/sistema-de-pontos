"""Implementação SQL concreta de `AtestadosRepositoryPort` (Sprint 1 — TASK-088 / ADR-008)."""
from typing import List, Optional

from sqlalchemy import text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlAtestadosRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def inserir_documento_prontuario(self, doc: dict) -> int:
        with self._session(write=True) as (conn, _):
            return int(
                conn.execute(
                    text("""
                        INSERT INTO documentos_prontuario (
                            empresa_id, colaborador_id, categoria, titulo,
                            arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes,
                            hash_sha256, visivel_colaborador, criado_por_usuario_id, criado_em
                        ) VALUES (
                            :empresa_id, :colaborador_id, :categoria, :titulo,
                            :arquivo_caminho, :arquivo_nome, :arquivo_mime, :arquivo_bytes,
                            :hash_sha256, :visivel_colaborador, :criado_por_usuario_id, :criado_em
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": doc.get("empresa_id", 1),
                        "colaborador_id": doc.get("colaborador_id"),
                        "categoria": doc["categoria"],
                        "titulo": doc["titulo"],
                        "arquivo_caminho": doc["arquivo_caminho"],
                        "arquivo_nome": doc["arquivo_nome"],
                        "arquivo_mime": doc["arquivo_mime"],
                        "arquivo_bytes": doc["arquivo_bytes"],
                        "hash_sha256": doc["hash_sha256"],
                        "visivel_colaborador": doc.get("visivel_colaborador", 0),
                        "criado_por_usuario_id": doc.get("criado_por_usuario_id"),
                        "criado_em": doc["criado_em"],
                    },
                ).scalar_one()
            )

    def buscar_documento_prontuario(self, doc_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM documentos_prontuario WHERE id = :doc_id"),
                {"doc_id": doc_id},
            ).mappings().first()
            return dict(row) if row else None

    def inserir_ajuste_atestado(self, dados_ajuste: dict, detalhes_atestado: dict) -> dict:
        with self._session(write=True) as (conn, _):
            ajuste_id = int(
                conn.execute(
                    text("""
                        INSERT INTO ajustes (
                            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                            justificativa, motivo_legal, anexo_nome, status
                        ) VALUES (
                            :colaborador_id, :data_ajuste, :hora_ajuste, 'ABONO_ATESTADO',
                            :justificativa, :motivo_legal, :anexo_nome, :status
                        )
                        RETURNING id
                    """),
                    {
                        "colaborador_id": dados_ajuste["colaborador_id"],
                        "data_ajuste": dados_ajuste["data_ajuste"],
                        "hora_ajuste": dados_ajuste.get("hora_ajuste") or "00:00",
                        "justificativa": dados_ajuste["justificativa"],
                        "motivo_legal": dados_ajuste["motivo_legal"],
                        "anexo_nome": detalhes_atestado.get("anexo_nome"),
                        "status": dados_ajuste.get("status", "PENDENTE"),
                    },
                ).scalar_one()
            )

            atestado_id = int(
                conn.execute(
                    text("""
                        INSERT INTO detalhes_atestado (
                            ajuste_id, data_inicio, data_fim, horas_abono,
                            cid, nome_medico, crm_medico, arquivo_id
                        ) VALUES (
                            :ajuste_id, :data_inicio, :data_fim, :horas_abono,
                            :cid, :nome_medico, :crm_medico, :arquivo_id
                        )
                        RETURNING id
                    """),
                    {
                        "ajuste_id": ajuste_id,
                        "data_inicio": detalhes_atestado["data_inicio"],
                        "data_fim": detalhes_atestado["data_fim"],
                        "horas_abono": detalhes_atestado.get("horas_abono", 0),
                        "cid": detalhes_atestado.get("cid"),
                        "nome_medico": detalhes_atestado.get("nome_medico"),
                        "crm_medico": detalhes_atestado.get("crm_medico"),
                        "arquivo_id": detalhes_atestado.get("arquivo_id"),
                    },
                ).scalar_one()
            )
            return {"id": atestado_id, "atestado_id": atestado_id, "ajuste_id": ajuste_id}

    def buscar_atestado_por_id(self, atestado_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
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
                    WHERE d.id = :atestado_id
                """),
                {"atestado_id": atestado_id},
            ).mappings().first()
            return dict(row) if row else None

    def listar_atestados_colaborador(self, colaborador_id: int) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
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
                    WHERE a.colaborador_id = :colaborador_id
                    ORDER BY d.id DESC
                """),
                {"colaborador_id": colaborador_id},
            ).mappings().all()
            return [dict(r) for r in rows]

    def atualizar_status_atestado(
        self,
        ajuste_id: int,
        status: str,
        aprovado_por: str,
        aprovador_usuario_id: int,
        justificativa_decisao: str,
        data_aprovacao: str,
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE ajustes
                    SET status = :status,
                        aprovado_por = :aprovado_por,
                        aprovador_usuario_id = :aprovador_usuario_id,
                        justificativa_decisao = :justificativa_decisao,
                        data_aprovacao = :data_aprovacao
                    WHERE id = :ajuste_id
                """),
                {
                    "status": status,
                    "aprovado_por": aprovado_por,
                    "aprovador_usuario_id": aprovador_usuario_id,
                    "justificativa_decisao": justificativa_decisao,
                    "data_aprovacao": data_aprovacao,
                    "ajuste_id": ajuste_id,
                },
            )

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
