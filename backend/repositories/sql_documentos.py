"""Implementação SQL concreta de `DocumentosRepositoryPort` (Sprint 3 — TASK-090)."""
from datetime import datetime
from typing import List, Optional

from ..database import get_connection
from .shared_queries import (
    registrar_auditoria_lgpd_sql,
    buscar_colaborador_por_id_sql,
    listar_liderados_gestor_sql,
)


class SqlDocumentosRepository:
    def __init__(self, conn=None):
        self._conn = conn
        self._in_tx = False

    def _acquire_conn(self):
        if self._conn is not None:
            return self._conn, False
        return get_connection(), True

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            return buscar_colaborador_por_id_sql(conn, colaborador_id)
        finally:
            if should_close:
                conn.close()

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            if role == "admin":
                c.execute("SELECT id, nome, matricula, departamento FROM colaboradores ORDER BY nome")
            elif role == "gestor":
                c.execute(
                    "SELECT id, nome, matricula, departamento FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome",
                    (colaborador_id, colaborador_id),
                )
            else:
                c.execute(
                    "SELECT id, nome, matricula, departamento FROM colaboradores WHERE id = ?",
                    (colaborador_id,),
                )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def obter_arvore_canonica(self, user: dict) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            role = user.get("role", "colaborador")
            colab_id = user.get("colaborador_id")

            if role in ("admin", "rh"):
                c.execute("SELECT id FROM colaboradores;")
                permitidos_ids = {r[0] for r in c.fetchall()}
            elif role == "gestor" and colab_id:
                liderados = listar_liderados_gestor_sql(conn, "gestor", int(colab_id))
                permitidos_ids = {c_item["id"] for c_item in liderados}
                permitidos_ids.add(int(colab_id))
            elif colab_id:
                permitidos_ids = {int(colab_id)}
            else:
                permitidos_ids = set()

            c.execute("SELECT id, nome, codigo, cidade, estado FROM unidades WHERE ativo = 1 ORDER BY nome;")
            unidades_rows = [dict(r) for r in c.fetchall()]

            if not unidades_rows:
                unidades_rows = [{
                    "id": 1,
                    "nome": "Unidade Matriz",
                    "codigo": "MATRIZ",
                    "cidade": "São Paulo",
                    "estado": "SP",
                }]

            c.execute("SELECT id, unidade_id, nome, codigo FROM setores WHERE ativo = 1 ORDER BY nome;")
            setores_rows = [dict(r) for r in c.fetchall()]

            c.execute("""
                SELECT id, nome, matricula, cargo, departamento, unidade_id, setor_id
                FROM colaboradores
                ORDER BY nome;
            """)
            colabs_rows = [dict(r) for r in c.fetchall()]

            c.execute("""
                SELECT colaborador_id, categoria, COUNT(*) as qtd
                FROM documentos_prontuario
                GROUP BY colaborador_id, categoria;
            """)
            counts_map = {}
            for r in c.fetchall():
                cid = r["colaborador_id"]
                cat = r["categoria"]
                qtd = r["qtd"]
                if cid not in counts_map:
                    counts_map[cid] = {}
                counts_map[cid][cat] = qtd

            subpastas_padrao = ["CONTRATOS", "ATESTADOS", "ESPELHOS", "ASO", "OUTROS"]

            arvore = []
            for u in unidades_rows:
                u_id = u["id"]
                u_setores = [s for s in setores_rows if s.get("unidade_id") == u_id]
                if not u_setores and u_id == 1 and setores_rows:
                    u_setores = setores_rows

                setores_list = []
                for s in u_setores:
                    s_id = s["id"]
                    s_colabs = []
                    for colab in colabs_rows:
                        if colab["id"] not in permitidos_ids:
                            continue

                        pertence = False
                        if colab.get("setor_id") == s_id:
                            pertence = True
                        elif colab.get("setor_id") is None and colab.get("departamento") == s["nome"]:
                            pertence = True
                        elif colab.get("setor_id") is None and (not colab.get("departamento") or colab.get("departamento") == "Geral") and s == u_setores[0]:
                            pertence = True

                        if pertence:
                            doc_counts = counts_map.get(colab["id"], {})
                            subpastas_detalhes = [
                                {"nome": sub, "total_documentos": doc_counts.get(sub, 0)}
                                for sub in subpastas_padrao
                            ]
                            s_colabs.append({
                                "id": colab["id"],
                                "nome": colab["nome"],
                                "matricula": colab.get("matricula"),
                                "cargo": colab.get("cargo"),
                                "subpastas": subpastas_padrao,
                                "pastas_detalhes": subpastas_detalhes,
                                "total_documentos": sum(doc_counts.values()),
                            })

                    setores_list.append({
                        "id": s["id"],
                        "nome": s["nome"],
                        "codigo": s.get("codigo"),
                        "colaboradores": s_colabs,
                    })

                arvore.append({
                    "id": u["id"],
                    "nome": u["nome"],
                    "codigo": u.get("codigo"),
                    "cidade": u.get("cidade"),
                    "estado": u.get("estado"),
                    "setores": setores_list,
                })

            return arvore
        finally:
            if should_close:
                conn.close()

    def listar_documentos(
        self,
        colaborador_id: Optional[int] = None,
        colaborador_ids_escopo: Optional[List[int]] = None,
        categoria: Optional[str] = None,
        busca: Optional[str] = None,
        visivel_colaborador_only: bool = False,
        excluir_atestados_terceiros_cid: Optional[int] = None,
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            clauses = ["1=1"]
            params: List[object] = []

            if colaborador_id is not None:
                clauses.append("d.colaborador_id = ?")
                params.append(colaborador_id)
            if colaborador_ids_escopo is not None:
                if not colaborador_ids_escopo:
                    return []
                ph = ", ".join(["?"] * len(colaborador_ids_escopo))
                clauses.append(f"d.colaborador_id IN ({ph})")
                params.extend(colaborador_ids_escopo)
            if categoria and categoria.upper() != "TODOS":
                clauses.append("d.categoria = ?")
                params.append(categoria.upper())
            if visivel_colaborador_only:
                clauses.append("COALESCE(d.visivel_colaborador, 0) = 1")
            if excluir_atestados_terceiros_cid is not None:
                clauses.append("(d.categoria != 'ATESTADO' OR d.colaborador_id = ?)")
                params.append(excluir_atestados_terceiros_cid)
            if busca and busca.strip():
                termo = f"%{busca.strip()}%"
                clauses.append(
                    "(LOWER(d.titulo) LIKE LOWER(?) OR LOWER(d.arquivo_nome) LIKE LOWER(?) OR LOWER(COALESCE(c.nome, '')) LIKE LOWER(?))"
                )
                params.extend([termo, termo, termo])

            c.execute(
                f"""
                SELECT
                    d.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento AS colaborador_departamento
                FROM documentos_prontuario d
                LEFT JOIN colaboradores c ON d.colaborador_id = c.id
                WHERE {' AND '.join(clauses)}
                ORDER BY d.id DESC
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def buscar_documento_por_id(self, doc_id: int) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT
                    d.*,
                    c.nome AS colaborador_nome,
                    c.gestor_id AS colaborador_gestor_id
                FROM documentos_prontuario d
                LEFT JOIN colaboradores c ON d.colaborador_id = c.id
                WHERE d.id = ?
                """,
                (doc_id,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def criar_documento(self, dados: dict) -> dict:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO documentos_prontuario (
                    empresa_id, colaborador_id, categoria, titulo,
                    arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes,
                    hash_sha256, visivel_colaborador, status_auditoria, criado_por_usuario_id, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados.get("empresa_id", 1),
                    dados.get("colaborador_id"),
                    dados["categoria"],
                    dados["titulo"],
                    dados["arquivo_caminho"],
                    dados["arquivo_nome"],
                    dados["arquivo_mime"],
                    dados["arquivo_bytes"],
                    dados["hash_sha256"],
                    1 if dados.get("visivel_colaborador", True) else 0,
                    dados.get("status_auditoria", "APROVADO"),
                    dados.get("criado_por_usuario_id"),
                    dados["criado_em"],
                ),
            )
            doc_id = int(c.lastrowid or 0)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return self.buscar_documento_por_id(doc_id) or {}

    def atualizar_documento(self, doc_id: int, dados: dict) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            set_clauses = []
            params = []
            if "categoria" in dados:
                set_clauses.append("categoria = ?")
                params.append(dados["categoria"])
            if "titulo" in dados:
                set_clauses.append("titulo = ?")
                params.append(dados["titulo"])
            if "visivel_colaborador" in dados:
                set_clauses.append("visivel_colaborador = ?")
                params.append(1 if dados["visivel_colaborador"] else 0)
            if "colaborador_id" in dados:
                set_clauses.append("colaborador_id = ?")
                params.append(dados["colaborador_id"])
            if not set_clauses:
                return self.buscar_documento_por_id(doc_id)
            params.append(doc_id)
            c.execute(f"UPDATE documentos_prontuario SET {', '.join(set_clauses)} WHERE id = ?", tuple(params))
            conn.commit()
            return self.buscar_documento_por_id(doc_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def excluir_documento(self, doc_id: int) -> bool:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("DELETE FROM documentos_prontuario WHERE id = ?", (doc_id,))
            deleted = c.rowcount > 0
            conn.commit()
            return deleted
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def listar_pastas(self, empresa_id: int = 1) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT p.*, COUNT(d.id) AS total_documentos
                FROM ged_configuracoes_pastas p
                LEFT JOIN documentos_prontuario d ON UPPER(d.categoria) = UPPER(p.slug) AND d.empresa_id = p.empresa_id
                WHERE p.empresa_id = ?
                GROUP BY p.id
                ORDER BY p.id ASC
                """,
                (empresa_id,),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def buscar_pasta_por_slug(self, slug: str, empresa_id: int = 1) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                "SELECT * FROM ged_configuracoes_pastas WHERE empresa_id = ? AND LOWER(slug) = LOWER(?)",
                (empresa_id, slug.strip()),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def criar_pasta(self, dados: dict) -> dict:
        conn = get_connection()
        try:
            c = conn.cursor()
            now_iso = dados.get("criado_em") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute(
                """
                INSERT INTO ged_configuracoes_pastas (
                    empresa_id, slug, nome, descricao, sigilo_nivel, retencao_anos, criptografar_em_repouso, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados.get("empresa_id", 1),
                    dados["slug"].strip().lower(),
                    dados["nome"].strip(),
                    dados.get("descricao", ""),
                    dados.get("sigilo_nivel", "GERAL").upper(),
                    int(dados.get("retencao_anos", 5)),
                    1 if dados.get("criptografar_em_repouso") else 0,
                    now_iso,
                ),
            )
            pasta_id = int(c.lastrowid or 0)
            conn.commit()
            c.execute("SELECT * FROM ged_configuracoes_pastas WHERE id = ?", (pasta_id,))
            return dict(c.fetchone() or {})
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def atualizar_pasta(self, pasta_id: int, dados: dict) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            set_clauses = []
            params = []
            if "nome" in dados:
                set_clauses.append("nome = ?")
                params.append(dados["nome"].strip())
            if "descricao" in dados:
                set_clauses.append("descricao = ?")
                params.append(dados["descricao"])
            if "sigilo_nivel" in dados:
                set_clauses.append("sigilo_nivel = ?")
                params.append(dados["sigilo_nivel"].upper())
            if "retencao_anos" in dados:
                set_clauses.append("retencao_anos = ?")
                params.append(int(dados["retencao_anos"]))
            if "criptografar_em_repouso" in dados:
                set_clauses.append("criptografar_em_repouso = ?")
                params.append(1 if dados["criptografar_em_repouso"] else 0)
            if not set_clauses:
                c.execute("SELECT * FROM ged_configuracoes_pastas WHERE id = ?", (pasta_id,))
                row = c.fetchone()
                return dict(row) if row else None
            params.append(pasta_id)
            c.execute(f"UPDATE ged_configuracoes_pastas SET {', '.join(set_clauses)} WHERE id = ?", tuple(params))
            conn.commit()
            c.execute("SELECT * FROM ged_configuracoes_pastas WHERE id = ?", (pasta_id,))
            row = c.fetchone()
            return dict(row) if row else None
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def excluir_pasta(self, pasta_id: int) -> bool:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("DELETE FROM ged_configuracoes_pastas WHERE id = ?", (pasta_id,))
            deleted = c.rowcount > 0
            conn.commit()
            return deleted
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def criar_envelope(self, dados: dict, signatarios: List[dict]) -> dict:
        conn = get_connection()
        try:
            c = conn.cursor()
            now_iso = dados.get("criado_em") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute(
                """
                INSERT INTO ged_envelopes_read_model (
                    stream_id, empresa_id, titulo, categoria, status,
                    documento_original_id, criado_por_usuario_id, prazo_limite,
                    hash_sha256_original, codigo_validacao, versao_event_stream, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados["stream_id"],
                    dados.get("empresa_id", 1),
                    dados["titulo"],
                    dados.get("categoria", "GERAL"),
                    dados.get("status", "PENDENTE"),
                    dados.get("documento_original_id"),
                    dados["criado_por_usuario_id"],
                    dados.get("prazo_limite"),
                    dados.get("hash_sha256_original"),
                    dados.get("codigo_validacao"),
                    1,
                    now_iso,
                ),
            )
            envelope_id = int(c.lastrowid or 0)

            for s in signatarios:
                c.execute(
                    """
                    INSERT INTO ged_signatarios_read_model (
                        envelope_id, ordem, papel, colaborador_id, nome, email, cpf, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        envelope_id,
                        int(s.get("ordem", 1)),
                        s.get("papel", "ASSINANTE_PRINCIPAL"),
                        s.get("colaborador_id"),
                        s["nome"],
                        s["email"],
                        s["cpf"],
                        "PENDENTE",
                    ),
                )
            conn.commit()
            return self.buscar_envelope_por_id(envelope_id) or {}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def buscar_envelope_por_id(self, envelope_id: int) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM ged_envelopes_read_model WHERE id = ?", (envelope_id,))
            row = c.fetchone()
            if not row:
                return None
            env = dict(row)
            c.execute(
                "SELECT * FROM ged_signatarios_read_model WHERE envelope_id = ? ORDER BY ordem ASC",
                (envelope_id,),
            )
            env["signatarios"] = [dict(r) for r in c.fetchall()]
            return env
        finally:
            conn.close()

    def listar_envelopes(self, empresa_id: int = 1, status: Optional[str] = None) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            if status:
                c.execute(
                    """
                    SELECT e.*, d.arquivo_nome, u.email as criador_email
                    FROM ged_envelopes_read_model e
                    LEFT JOIN documentos_prontuario d ON e.documento_original_id = d.id
                    LEFT JOIN usuarios u ON e.criado_por_usuario_id = u.id
                    WHERE e.empresa_id = ? AND UPPER(e.status) = UPPER(?)
                    ORDER BY e.id DESC
                    """,
                    (empresa_id, status.strip()),
                )
            else:
                c.execute(
                    """
                    SELECT e.*, d.arquivo_nome, u.email as criador_email
                    FROM ged_envelopes_read_model e
                    LEFT JOIN documentos_prontuario d ON e.documento_original_id = d.id
                    LEFT JOIN usuarios u ON e.criado_por_usuario_id = u.id
                    WHERE e.empresa_id = ?
                    ORDER BY e.id DESC
                    """,
                    (empresa_id,),
                )
            envelopes = [dict(r) for r in c.fetchall()]
            for env in envelopes:
                c.execute(
                    "SELECT id, nome, email, cpf, papel, status, ordem FROM ged_signatarios_read_model WHERE envelope_id = ? ORDER BY ordem ASC",
                    (env["id"],),
                )
                env["signatarios"] = [dict(s) for s in c.fetchall()]
            return envelopes
        finally:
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
        conn, should_close = self._acquire_conn()
        try:
            registrar_auditoria_lgpd_sql(
                conn=conn,
                usuario_id=usuario_id,
                acao=acao,
                tipo_recurso=tipo_recurso,
                recurso_id=recurso_id,
                detalhes=detalhes,
                ip_origem=ip_origem,
            )
        finally:
            if should_close:
                conn.close()
