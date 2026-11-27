"""Implementação SQL concreta de `DocumentosRepositoryPort` (Sprint 3 — TASK-090 / ADR-008)."""
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import bindparam, text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlDocumentosRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if role == "admin":
                rows = conn.execute(
                    text("SELECT id, nome, matricula, departamento FROM colaboradores ORDER BY nome")
                ).mappings().all()
            elif role == "gestor":
                rows = conn.execute(
                    text("SELECT id, nome, matricula, departamento FROM colaboradores WHERE gestor_id = :cid OR id = :cid ORDER BY nome"),
                    {"cid": colaborador_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("SELECT id, nome, matricula, departamento FROM colaboradores WHERE id = :cid"),
                    {"cid": colaborador_id},
                ).mappings().all()
            return [dict(r) for r in rows]

    def listar_documentos(
        self,
        colaborador_id: Optional[int] = None,
        colaborador_ids_escopo: Optional[List[int]] = None,
        categoria: Optional[str] = None,
        busca: Optional[str] = None,
        visivel_colaborador_only: bool = False,
        excluir_atestados_terceiros_cid: Optional[int] = None,
    ) -> List[dict]:
        if colaborador_ids_escopo is not None and not colaborador_ids_escopo:
            return []

        clauses = ["1=1"]
        params: dict[str, Any] = {}

        if colaborador_id is not None:
            clauses.append("d.colaborador_id = :colaborador_id")
            params["colaborador_id"] = colaborador_id
        if colaborador_ids_escopo is not None:
            clauses.append("d.colaborador_id IN :colaborador_ids_escopo")
            params["colaborador_ids_escopo"] = list(colaborador_ids_escopo)
        if categoria and categoria.upper() != "TODOS":
            clauses.append("d.categoria = :categoria")
            params["categoria"] = categoria.upper()
        if visivel_colaborador_only:
            clauses.append("COALESCE(d.visivel_colaborador, 0) = 1")
        if excluir_atestados_terceiros_cid is not None:
            clauses.append("(d.categoria != 'ATESTADO' OR d.colaborador_id = :terceiros_cid)")
            params["terceiros_cid"] = excluir_atestados_terceiros_cid
        if busca and busca.strip():
            params["busca_termo"] = f"%{busca.strip()}%"
            clauses.append(
                "(LOWER(d.titulo) LIKE LOWER(:busca_termo) OR LOWER(d.arquivo_nome) LIKE LOWER(:busca_termo) OR LOWER(COALESCE(c.nome, '')) LIKE LOWER(:busca_termo))"
            )

        stmt = text(f"""
            SELECT
                d.*,
                c.nome AS colaborador_nome,
                c.matricula AS colaborador_matricula,
                c.departamento AS colaborador_departamento
            FROM documentos_prontuario d
            LEFT JOIN colaboradores c ON d.colaborador_id = c.id
            WHERE {' AND '.join(clauses)}
            ORDER BY d.id DESC
        """)
        if colaborador_ids_escopo is not None:
            stmt = stmt.bindparams(bindparam("colaborador_ids_escopo", expanding=True))

        with self._session(write=False) as (conn, _):
            return [dict(r) for r in conn.execute(stmt, params).mappings().all()]

    def buscar_documento_por_id(self, doc_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT
                        d.*,
                        c.nome AS colaborador_nome,
                        c.gestor_id AS colaborador_gestor_id
                    FROM documentos_prontuario d
                    LEFT JOIN colaboradores c ON d.colaborador_id = c.id
                    WHERE d.id = :doc_id
                """),
                {"doc_id": doc_id},
            ).mappings().first()
            return dict(row) if row else None

    def criar_documento(self, dados: dict) -> dict:
        with self._session(write=True) as (conn, _):
            doc_id = int(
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
                        "empresa_id": dados.get("empresa_id", 1),
                        "colaborador_id": dados.get("colaborador_id"),
                        "categoria": dados["categoria"],
                        "titulo": dados["titulo"],
                        "arquivo_caminho": dados["arquivo_caminho"],
                        "arquivo_nome": dados["arquivo_nome"],
                        "arquivo_mime": dados["arquivo_mime"],
                        "arquivo_bytes": dados["arquivo_bytes"],
                        "hash_sha256": dados["hash_sha256"],
                        "visivel_colaborador": 1 if dados.get("visivel_colaborador", True) else 0,
                        "criado_por_usuario_id": dados.get("criado_por_usuario_id"),
                        "criado_em": dados["criado_em"],
                    },
                ).scalar_one()
            )
        return self.buscar_documento_por_id(doc_id) or {}

    def atualizar_documento(self, doc_id: int, dados: dict) -> Optional[dict]:
        set_clauses = []
        params: dict[str, Any] = {}
        if "categoria" in dados:
            set_clauses.append("categoria = :categoria")
            params["categoria"] = dados["categoria"]
        if "titulo" in dados:
            set_clauses.append("titulo = :titulo")
            params["titulo"] = dados["titulo"]
        if "visivel_colaborador" in dados:
            set_clauses.append("visivel_colaborador = :visivel_colaborador")
            params["visivel_colaborador"] = 1 if dados["visivel_colaborador"] else 0
        if "colaborador_id" in dados:
            set_clauses.append("colaborador_id = :colaborador_id")
            params["colaborador_id"] = dados["colaborador_id"]
        if not set_clauses:
            return self.buscar_documento_por_id(doc_id)

        params["doc_id"] = doc_id
        with self._session(write=True) as (conn, _):
            conn.execute(
                text(f"UPDATE documentos_prontuario SET {', '.join(set_clauses)} WHERE id = :doc_id"),
                params,
            )
        return self.buscar_documento_por_id(doc_id)

    def excluir_documento(self, doc_id: int) -> bool:
        with self._session(write=True) as (conn, _):
            res = conn.execute(
                text("DELETE FROM documentos_prontuario WHERE id = :doc_id"),
                {"doc_id": doc_id},
            )
            return (res.rowcount or 0) > 0

    def listar_pastas(self, empresa_id: int = 1) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT p.*, COUNT(d.id) AS total_documentos
                    FROM ged_configuracoes_pastas p
                    LEFT JOIN documentos_prontuario d ON UPPER(d.categoria) = UPPER(p.slug) AND d.empresa_id = p.empresa_id
                    WHERE p.empresa_id = :empresa_id
                    GROUP BY p.id
                    ORDER BY p.id ASC
                """),
                {"empresa_id": empresa_id},
            ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_pasta_por_slug(self, slug: str, empresa_id: int = 1) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM ged_configuracoes_pastas WHERE empresa_id = :empresa_id AND LOWER(slug) = LOWER(:slug)"),
                {"empresa_id": empresa_id, "slug": slug.strip()},
            ).mappings().first()
            return dict(row) if row else None

    def criar_pasta(self, dados: dict) -> dict:
        now_val = dados.get("criado_em") or datetime.now()
        with self._session(write=True) as (conn, _):
            pasta_id = int(
                conn.execute(
                    text("""
                        INSERT INTO ged_configuracoes_pastas (
                            empresa_id, slug, nome, descricao, sigilo_nivel, retencao_anos, criptografar_em_repouso, criado_em
                        ) VALUES (
                            :empresa_id, :slug, :nome, :descricao, :sigilo_nivel, :retencao_anos, :criptografar_em_repouso, :criado_em
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": dados.get("empresa_id", 1),
                        "slug": dados["slug"].strip().lower(),
                        "nome": dados["nome"].strip(),
                        "descricao": dados.get("descricao", ""),
                        "sigilo_nivel": dados.get("sigilo_nivel", "GERAL").upper(),
                        "retencao_anos": int(dados.get("retencao_anos", 5)),
                        "criptografar_em_repouso": 1 if dados.get("criptografar_em_repouso") else 0,
                        "criado_em": now_val,
                    },
                ).scalar_one()
            )
            row = conn.execute(
                text("SELECT * FROM ged_configuracoes_pastas WHERE id = :pasta_id"),
                {"pasta_id": pasta_id},
            ).mappings().first()
            return dict(row) if row else {}

    def atualizar_pasta(self, pasta_id: int, dados: dict) -> Optional[dict]:
        set_clauses = []
        params: dict[str, Any] = {}
        if "nome" in dados:
            set_clauses.append("nome = :nome")
            params["nome"] = dados["nome"].strip()
        if "descricao" in dados:
            set_clauses.append("descricao = :descricao")
            params["descricao"] = dados["descricao"]
        if "sigilo_nivel" in dados:
            set_clauses.append("sigilo_nivel = :sigilo_nivel")
            params["sigilo_nivel"] = dados["sigilo_nivel"].upper()
        if "retencao_anos" in dados:
            set_clauses.append("retencao_anos = :retencao_anos")
            params["retencao_anos"] = int(dados["retencao_anos"])
        if "criptografar_em_repouso" in dados:
            set_clauses.append("criptografar_em_repouso = :criptografar_em_repouso")
            params["criptografar_em_repouso"] = 1 if dados["criptografar_em_repouso"] else 0

        with self._session(write=bool(set_clauses)) as (conn, _):
            if set_clauses:
                params["pasta_id"] = pasta_id
                conn.execute(
                    text(f"UPDATE ged_configuracoes_pastas SET {', '.join(set_clauses)} WHERE id = :pasta_id"),
                    params,
                )
            row = conn.execute(
                text("SELECT * FROM ged_configuracoes_pastas WHERE id = :pasta_id"),
                {"pasta_id": pasta_id},
            ).mappings().first()
            return dict(row) if row else None

    def excluir_pasta(self, pasta_id: int) -> bool:
        with self._session(write=True) as (conn, _):
            res = conn.execute(
                text("DELETE FROM ged_configuracoes_pastas WHERE id = :pasta_id"),
                {"pasta_id": pasta_id},
            )
            return (res.rowcount or 0) > 0

    def criar_envelope(self, dados: dict, signatarios: List[dict]) -> dict:
        now_val = dados.get("criado_em") or datetime.now()
        with self._session(write=True) as (conn, _):
            envelope_id = int(
                conn.execute(
                    text("""
                        INSERT INTO ged_envelopes_read_model (
                            stream_id, empresa_id, titulo, categoria, status,
                            documento_original_id, criado_por_usuario_id, prazo_limite,
                            hash_sha256_original, codigo_validacao, versao_event_stream, criado_em
                        ) VALUES (
                            :stream_id, :empresa_id, :titulo, :categoria, :status,
                            :documento_original_id, :criado_por_usuario_id, :prazo_limite,
                            :hash_sha256_original, :codigo_validacao, 1, :criado_em
                        )
                        RETURNING id
                    """),
                    {
                        "stream_id": dados["stream_id"],
                        "empresa_id": dados.get("empresa_id", 1),
                        "titulo": dados["titulo"],
                        "categoria": dados.get("categoria", "GERAL"),
                        "status": dados.get("status", "PENDENTE"),
                        "documento_original_id": dados.get("documento_original_id"),
                        "criado_por_usuario_id": dados["criado_por_usuario_id"],
                        "prazo_limite": dados.get("prazo_limite"),
                        "hash_sha256_original": dados.get("hash_sha256_original"),
                        "codigo_validacao": dados.get("codigo_validacao"),
                        "criado_em": now_val,
                    },
                ).scalar_one()
            )

            for s in signatarios:
                conn.execute(
                    text("""
                        INSERT INTO ged_signatarios_read_model (
                            envelope_id, ordem, papel, colaborador_id, nome, email, cpf, status
                        ) VALUES (
                            :envelope_id, :ordem, :papel, :colaborador_id, :nome, :email, :cpf, 'PENDENTE'
                        )
                    """),
                    {
                        "envelope_id": envelope_id,
                        "ordem": int(s.get("ordem", 1)),
                        "papel": s.get("papel", "ASSINANTE_PRINCIPAL"),
                        "colaborador_id": s.get("colaborador_id"),
                        "nome": s["nome"],
                        "email": s["email"],
                        "cpf": s["cpf"],
                    },
                )
        return self.buscar_envelope_por_id(envelope_id) or {}

    def buscar_envelope_por_id(self, envelope_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM ged_envelopes_read_model WHERE id = :envelope_id"),
                {"envelope_id": envelope_id},
            ).mappings().first()
            if not row:
                return None
            env = dict(row)
            sigs = conn.execute(
                text("SELECT * FROM ged_signatarios_read_model WHERE envelope_id = :envelope_id ORDER BY ordem ASC"),
                {"envelope_id": envelope_id},
            ).mappings().all()
            env["signatarios"] = [dict(r) for r in sigs]
            return env

    def listar_envelopes(self, empresa_id: int = 1, status: Optional[str] = None) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if status:
                rows = conn.execute(
                    text("""
                        SELECT e.*, d.arquivo_nome, u.email AS criador_email
                        FROM ged_envelopes_read_model e
                        LEFT JOIN documentos_prontuario d ON e.documento_original_id = d.id
                        LEFT JOIN usuarios u ON e.criado_por_usuario_id = u.id
                        WHERE e.empresa_id = :empresa_id AND UPPER(e.status) = UPPER(:status)
                        ORDER BY e.id DESC
                    """),
                    {"empresa_id": empresa_id, "status": status.strip()},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT e.*, d.arquivo_nome, u.email AS criador_email
                        FROM ged_envelopes_read_model e
                        LEFT JOIN documentos_prontuario d ON e.documento_original_id = d.id
                        LEFT JOIN usuarios u ON e.criado_por_usuario_id = u.id
                        WHERE e.empresa_id = :empresa_id
                        ORDER BY e.id DESC
                    """),
                    {"empresa_id": empresa_id},
                ).mappings().all()
            envelopes = [dict(r) for r in rows]
            for env in envelopes:
                sigs = conn.execute(
                    text("SELECT id, nome, email, cpf, papel, status, ordem FROM ged_signatarios_read_model WHERE envelope_id = :envelope_id ORDER BY ordem ASC"),
                    {"envelope_id": env["id"]},
                ).mappings().all()
                env["signatarios"] = [dict(s) for s in sigs]
            return envelopes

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
