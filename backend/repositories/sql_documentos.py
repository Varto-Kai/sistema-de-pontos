"""Implementação SQL concreta de `DocumentosRepositoryPort` (Sprint 3 — TASK-090)."""
from datetime import datetime
from typing import List, Optional

from ..database import get_connection


class SqlDocumentosRepository:
    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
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
                    hash_sha256, visivel_colaborador, criado_por_usuario_id, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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

    def registrar_auditoria_lgpd(
        self,
        usuario_id: Optional[int],
        acao: str,
        tipo_recurso: str,
        recurso_id: Optional[str] = None,
        detalhes: Optional[str] = None,
        ip_origem: str = "127.0.0.1",
    ) -> None:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO auditoria_lgpd (usuario_id, acao, tipo_recurso, recurso_id, detalhes, ip_origem, criado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario_id,
                    acao,
                    tipo_recurso,
                    recurso_id,
                    detalhes,
                    ip_origem,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                ),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
