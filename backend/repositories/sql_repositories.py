import threading

_sqlite_nsr_lock = threading.RLock()
_sqlite_admin_lock = threading.RLock()
_sqlite_user_lock = threading.RLock()
"""
Camada Interface Adapters — Gateways / Repositórios SQL Concretos (`backend/repositories/`).

Implementa os contratos `typing.Protocol` definidos em `backend/core/ports.py`
utilizando a engine SQLAlchemy / PostgreSQL 16 (`backend/database.py`).
"""
import calendar
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Any
from .base import SqlRepositoryBase
from .shared_queries import (
    registrar_auditoria_lgpd_sql,
    buscar_colaborador_por_id_sql,
    listar_liderados_gestor_sql,
)


class SqlIdentidadeRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `IdentidadeRepositoryPort`."""

    def __init__(self, conn=None):
        super().__init__(conn=conn)

    def executar_com_trava_admin(self, operacao):
        from .unit_of_work import SqlUnitOfWork
        with SqlUnitOfWork(conn=self._conn, lock_mode="admin") as uow:
            return operacao(uow.repo(SqlIdentidadeRepository))

    def fechar(self) -> None:
        pass

    def buscar_usuario_por_id(self, user_id: int) -> Optional[dict]:
        with _sqlite_user_lock:
            conn, should_close = self._acquire_conn()
            try:
                c = conn.cursor()
                c.execute("""
                SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
                FROM usuarios u
                LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                WHERE u.id = ?
                """, (user_id,))
                row = c.fetchone()
                return dict(row) if row else None
            finally:
                if should_close:
                    conn.close()

    def buscar_usuario_por_email(self, email: str) -> Optional[dict]:
        with _sqlite_admin_lock:
            conn, should_close = self._acquire_conn()
            try:
                c = conn.cursor()
                c.execute("""
                SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
                FROM usuarios u
                LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                WHERE LOWER(u.email) = ? AND u.ativo = 1
                """, (email.lower().strip(),))
                row = c.fetchone()
                return dict(row) if row else None
            finally:
                if should_close:
                    conn.close()

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with _sqlite_admin_lock:
            conn, should_close = self._acquire_conn()
            try:
                c = conn.cursor()
                c.execute("""
                SELECT c.*, e.razao_social as empresa_nome
                FROM colaboradores c
                LEFT JOIN empresas e ON c.empresa_id = e.id
                WHERE c.id = ?
                """, (colaborador_id,))
                row = c.fetchone()
                return dict(row) if row else None
            finally:
                if should_close:
                    conn.close()

    def registrar_consentimento_lgpd(
        self, usuario_id: int, versao_termo: str, ip_origem: str, aceito_em: str
    ) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO termos_consentimento_lgpd (usuario_id, versao_termo, conteudo_resumo, ip_origem, aceito_em)
            VALUES (?, ?, 'Termo de Ciência de Coleta de Ponto e Biometria Facial para Fins Trabalhistas (Art. 7, II e Art. 11, II, a da LGPD)', ?, ?)
            """, (usuario_id, versao_termo, ip_origem, aceito_em))

            c.execute("""
            UPDATE usuarios 
            SET termo_lgpd_aceito = 1, termo_lgpd_data = ? 
            WHERE id = ?
            """, (aceito_em, usuario_id))
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def registrar_auditoria_lgpd(
        self,
        usuario_id: Optional[int],
        acao: str,
        tipo_recurso: str,
        recurso_id: Optional[str] = None,
        detalhes: Optional[str] = None,
        ip_origem: str = "127.0.0.1"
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

    def listar_auditoria_lgpd(self) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM auditoria_lgpd ORDER BY id DESC")
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_contadores_sistema(self) -> dict:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as total FROM marcacoes")
            tot_marcacoes = c.fetchone()["total"]
            c.execute("SELECT COUNT(*) as total FROM colaboradores")
            tot_colaboradores = c.fetchone()["total"]
            c.execute("SELECT COUNT(*) as total FROM ajustes WHERE status='PENDENTE'")
            tot_ajustes = c.fetchone()["total"]
            return {
                "total_colaboradores": tot_colaboradores,
                "total_marcacoes": tot_marcacoes,
                "ajustes_pendentes": tot_ajustes
            }
        finally:
            if should_close:
                conn.close()

    def obter_empresa_padrao(self) -> dict:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM empresas LIMIT 1")
            row = c.fetchone()
            return dict(row) if row else {}
        finally:
            if should_close:
                conn.close()

    def listar_colaboradores_visiveis(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            if role == "admin":
                c.execute("SELECT * FROM colaboradores ORDER BY nome")
            elif role == "gestor":
                c.execute(
                    "SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY nome",
                    (colaborador_id, colaborador_id)
                )
            else:
                c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def criar_convite(self, convite_data: dict) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO convites_usuario (
                token_hash, email, role, colaborador_id, expira_em, criado_em, revogado, criado_por_usuario_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                convite_data["token_hash"],
                convite_data["email"].lower().strip(),
                convite_data["role"],
                convite_data.get("colaborador_id"),
                convite_data["expira_em"],
                convite_data["criado_em"],
                convite_data.get("revogado", 0),
                convite_data.get("criado_por_usuario_id"),
            ))
            convite_id = c.lastrowid
            if should_close:
                if should_close:
                    conn.commit()
            return int(convite_id or 0)
        finally:
            if should_close:
                conn.close()

    def buscar_convite_por_id(self, convite_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT cv.*, c.nome as colaborador_nome, c.matricula, c.cargo, e.razao_social as empresa_nome
            FROM convites_usuario cv
            LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
            LEFT JOIN empresas e ON c.empresa_id = e.id
            WHERE cv.id = ?
            """, (convite_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def buscar_convite_por_hash(self, token_hash: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT cv.*, c.nome as colaborador_nome, c.matricula, c.cargo, e.razao_social as empresa_nome
            FROM convites_usuario cv
            LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
            LEFT JOIN empresas e ON c.empresa_id = e.id
            WHERE cv.token_hash = ?
            """, (token_hash,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def buscar_ultimo_convite_por_email(self, email: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT cv.*, c.nome as colaborador_nome, c.matricula, c.cargo, e.razao_social as empresa_nome
            FROM convites_usuario cv
            LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
            LEFT JOIN empresas e ON c.empresa_id = e.id
            WHERE LOWER(cv.email) = ?
            ORDER BY cv.id DESC LIMIT 1
            """, (email.lower().strip(),))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def revogar_convites_por_email(self, email: str) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            UPDATE convites_usuario
            SET revogado = 1
            WHERE LOWER(email) = ? AND usado_em IS NULL AND revogado = 0
            """, (email.lower().strip(),))
            affected = c.rowcount
            if should_close:
                if should_close:
                    conn.commit()
            return affected
        finally:
            if should_close:
                conn.close()

    def marcar_convite_usado(self, convite_id: int, usado_em: Optional[str] = None) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            ts = usado_em or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            c.execute("""
            UPDATE convites_usuario
            SET usado_em = ?
            WHERE id = ?
            """, (ts, convite_id))
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def listar_convites(
        self, status: Optional[str] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT cv.*, c.nome as colaborador_nome, c.matricula, c.cargo
            FROM convites_usuario cv
            LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
            ORDER BY cv.id DESC
            """)
            rows = [dict(r) for r in c.fetchall()]
            now_utc = datetime.now(timezone.utc)
            enriched = []
            for r in rows:
                if r.get("usado_em"):
                    st = "CONCLUIDO"
                elif r.get("revogado"):
                    st = "REVOGADO"
                else:
                    exp_str = r.get("expira_em", "")
                    try:
                        exp_dt = datetime.fromisoformat(exp_str.replace("Z", "+00:00"))
                        if exp_dt.tzinfo is None:
                            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
                        st = "EXPIRADO" if now_utc >= exp_dt else "PENDENTE"
                        horas_rest = max(0, int((exp_dt - now_utc).total_seconds() // 3600))
                    except Exception:
                        st = "PENDENTE"
                        horas_rest = 0
                    r["horas_restantes"] = horas_rest
                if "horas_restantes" not in r:
                    r["horas_restantes"] = 0
                r["status"] = st
                if status and status.upper() != "TODOS" and st != status.upper():
                    continue
                enriched.append(r)
            return enriched[offset: offset + limit]
        finally:
            if should_close:
                conn.close()

    def contar_usuarios_ativos(self) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as count FROM usuarios WHERE ativo = 1")
            row = c.fetchone()
            return int(row["count"]) if row else 0
        finally:
            if should_close:
                conn.close()

    def contar_admins_ativos(self) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as count FROM usuarios WHERE role = 'admin' AND ativo = 1")
            row = c.fetchone()
            return int(row["count"]) if row else 0
        finally:
            if should_close:
                conn.close()

    def contar_convites_por_email(self, email: str) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) as count FROM convites_usuario WHERE LOWER(email) = ?", (email.lower().strip(),))
            row = c.fetchone()
            return int(row["count"]) if row else 0
        finally:
            if should_close:
                conn.close()

    def criar_ou_ativar_usuario_onboarding(self, user_data: dict) -> dict:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            email_norm = user_data["email"].lower().strip()
            c.execute("SELECT * FROM usuarios WHERE LOWER(email) = ?", (email_norm,))
            existing = c.fetchone()
            now_str = user_data.get("criado_em") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            versao_termo = user_data.get("termo_lgpd_versao", "1.0-2026")
            ip_origem = user_data.get("ip_origem", "127.0.0.1")

            if existing:
                user_id = existing["id"]
                c.execute("""
                UPDATE usuarios
                SET senha_hash = ?, role = ?, colaborador_id = COALESCE(?, colaborador_id),
                    ativo = 1, termo_lgpd_aceito = 1, termo_lgpd_data = ?
                WHERE id = ?
                """, (
                    user_data["senha_hash"],
                    user_data["role"],
                    user_data.get("colaborador_id"),
                    now_str,
                    user_id
                ))
            else:
                c.execute("""
                INSERT INTO usuarios (
                    colaborador_id, email, senha_hash, role, ativo, termo_lgpd_aceito, termo_lgpd_data, criado_em
                ) VALUES (?, ?, ?, ?, 1, 1, ?, ?)
                """, (
                    user_data.get("colaborador_id"),
                    email_norm,
                    user_data["senha_hash"],
                    user_data["role"],
                    now_str,
                    now_str
                ))
                user_id = c.lastrowid

            c.execute("""
            INSERT INTO termos_consentimento_lgpd (usuario_id, versao_termo, conteudo_resumo, ip_origem, aceito_em)
            VALUES (?, ?, 'Termo de Ciência de Coleta de Ponto e Biometria Facial para Fins Trabalhistas (Art. 7, II e Art. 11, II, a da LGPD)', ?, ?)
            """, (user_id, versao_termo, ip_origem, now_str))

            if should_close:
                if should_close:
                    conn.commit()

            c.execute("""
            SELECT u.*, c.nome as colaborador_nome, c.matricula, c.cargo, c.gestor_id
            FROM usuarios u
            LEFT JOIN colaboradores c ON u.colaborador_id = c.id
            WHERE u.id = ?
            """, (user_id,))
            row = c.fetchone()
            return dict(row) if row else {}
        finally:
            if should_close:
                conn.close()

    def atualizar_role_usuario(self, user_id: int, nova_role: str) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("UPDATE usuarios SET role = ? WHERE id = ?", (nova_role, user_id))
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def inativar_usuario(self, user_id: int) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "UPDATE usuarios SET ativo = 0, token_version = COALESCE(token_version, 1) + 1 WHERE id = ?",
                (user_id,),
            )
            if should_close:
                conn.commit()
        finally:
            if should_close:
                conn.close()

    def listar_usuarios(self) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT u.id, u.email, u.role, u.ativo, u.colaborador_id, u.termo_lgpd_aceito, u.criado_em,
                   c.nome as colaborador_nome, c.matricula, c.cargo
            FROM usuarios u
            LEFT JOIN colaboradores c ON u.colaborador_id = c.id
            ORDER BY u.id ASC
            """)
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_configuracao(self, chave: str) -> Optional[str]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT valor FROM configuracoes_sistema WHERE chave = ?", (chave,))
            row = c.fetchone()
            return row["valor"] if row else None
        finally:
            if should_close:
                conn.close()

    def salvar_configuracao(self, chave: str, valor: str) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            c.execute("SELECT 1 FROM configuracoes_sistema WHERE chave = ?", (chave,))
            if c.fetchone():
                c.execute(
                    "UPDATE configuracoes_sistema SET valor = ?, atualizado_em = ? WHERE chave = ?",
                    (valor, now_str, chave)
                )
            else:
                c.execute(
                    "INSERT INTO configuracoes_sistema (chave, valor, atualizado_em) VALUES (?, ?, ?)",
                    (chave, valor, now_str)
                )
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def salvar_lote_convite(self, lote_data: dict) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO lotes_convite (id, total, enviados, falhas, status, criado_em, criado_por)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                lote_data["id"],
                lote_data["total"],
                lote_data.get("enviados", 0),
                lote_data.get("falhas", 0),
                lote_data.get("status", "processando"),
                lote_data["criado_em"],
                lote_data["criado_por"],
            ))
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def atualizar_progresso_lote_convite(
        self, lote_id: str, enviados: int, falhas: int, status: str
    ) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            UPDATE lotes_convite
            SET enviados = ?, falhas = ?, status = ?
            WHERE id = ?
            """, (enviados, falhas, status, lote_id))
            if should_close:
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()

    def buscar_lote_convite(self, lote_id: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM lotes_convite WHERE id = ?", (lote_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def incrementar_token_version(self, user_id: int) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "UPDATE usuarios SET token_version = COALESCE(token_version, 1) + 1 WHERE id = ?",
                (user_id,),
            )
            c.execute("SELECT token_version FROM usuarios WHERE id = ?", (user_id,))
            row = c.fetchone()
            if should_close:
                conn.commit()
            return int(row["token_version"]) if row else 0
        finally:
            if should_close:
                conn.close()

    def atualizar_senha_e_revogar_sessoes(self, user_id: int, senha_hash: str) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "UPDATE usuarios SET senha_hash = ?, token_version = COALESCE(token_version, 1) + 1 WHERE id = ?",
                (senha_hash, user_id),
            )
            c.execute("SELECT token_version FROM usuarios WHERE id = ?", (user_id,))
            row = c.fetchone()
            if should_close:
                conn.commit()
            return int(row["token_version"]) if row else 0
        finally:
            if should_close:
                conn.close()

    def criar_token_recuperacao_senha(self, token_data: dict) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO tokens_recuperacao_senha (
                    usuario_id, email, token_hash, expira_em, criado_em, revogado, ip_solicitacao
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    token_data["usuario_id"],
                    token_data["email"].lower().strip(),
                    token_data["token_hash"],
                    token_data["expira_em"],
                    token_data["criado_em"],
                    token_data.get("revogado", 0),
                    token_data.get("ip_solicitacao"),
                ),
            )
            token_id = c.lastrowid
            if should_close:
                conn.commit()
            return int(token_id or 0)
        finally:
            if should_close:
                conn.close()

    def buscar_token_recuperacao_por_hash(self, token_hash: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM tokens_recuperacao_senha WHERE token_hash = ?", (token_hash,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def revogar_tokens_recuperacao_usuario(self, usuario_id: int) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE tokens_recuperacao_senha
                SET revogado = 1
                WHERE usuario_id = ? AND usado_em IS NULL AND revogado = 0
                """,
                (usuario_id,),
            )
            affected = c.rowcount
            if should_close:
                conn.commit()
            return int(affected or 0)
        finally:
            if should_close:
                conn.close()

    def marcar_token_recuperacao_usado(self, token_id: int, usado_em: Optional[str] = None) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            ts = usado_em or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            c.execute(
                "UPDATE tokens_recuperacao_senha SET usado_em = ? WHERE id = ?",
                (ts, token_id),
            )
            if should_close:
                conn.commit()
        finally:
            if should_close:
                conn.close()

    def consumir_token_e_atualizar_senha(
        self, token_id: int, user_id: int, senha_hash: str, usado_em: str
    ) -> Optional[int]:
        with _sqlite_user_lock:
            conn, should_close = self._acquire_conn()
            try:
                c = conn.cursor()
                c.execute(
                    """
                    UPDATE tokens_recuperacao_senha
                    SET usado_em = ?
                    WHERE id = ? AND usuario_id = ? AND usado_em IS NULL AND revogado = 0
                    """,
                    (usado_em, token_id, user_id),
                )
                if int(c.rowcount or 0) != 1:
                    if should_close:
                        conn.rollback()
                    return None

                c.execute(
                    "UPDATE usuarios SET senha_hash = ?, token_version = COALESCE(token_version, 1) + 1 WHERE id = ?",
                    (senha_hash, user_id),
                )
                c.execute("SELECT token_version FROM usuarios WHERE id = ?", (user_id,))
                row = c.fetchone()
                if should_close:
                    conn.commit()
                return int(row["token_version"]) if row else 0
            except Exception:
                if should_close:
                    conn.rollback()
                raise
            finally:
                if should_close:
                    conn.close()


class SqlRepPRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `RepPRepositoryPort`."""

    def __init__(self, conn=None):
        self._conn = conn
        self._has_nsr_lock = False


    def _get_conn(self):
        if self._conn is None:
            self._conn, _ = self._acquire_conn()
        return self._conn

    def fechar(self) -> None:
        try:
            if self._has_nsr_lock:
                self._has_nsr_lock = False
                _sqlite_nsr_lock.release()
        finally:
            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None
        

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        return buscar_colaborador_por_id_sql(self._get_conn(), colaborador_id)

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        c = self._get_conn().cursor()
        c.execute("SELECT * FROM empresas WHERE id = ?", (empresa_id,))
        row = c.fetchone()
        return dict(row) if row else {}

    def buscar_marcacao_por_idempotency_key(
        self, colaborador_id: int, idempotency_key: str
    ) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            c = conn.cursor()
            c.execute("""
            SELECT m.*, c.nome as colaborador_nome, c.cpf as colaborador_cpf
            FROM marcacoes m
            JOIN colaboradores c ON m.colaborador_id = c.id
            WHERE m.colaborador_id = ? AND m.idempotency_key = ?
            LIMIT 1
            """, (colaborador_id, idempotency_key))
            row = c.fetchone()
            if row:
                return dict(row)

            # Fallback na fonte oficial (event_store) caso a projeção ainda não tenha sido gravada
            import json as _json
            c.execute("""
            SELECT payload FROM event_store
            WHERE stream_id = 'rep_p-global' AND aggregate_id = ? AND event_type = 'MarcacaoRegistrada'
            ORDER BY version DESC LIMIT 20
            """, (str(colaborador_id),))
            for ev_row in c.fetchall():
                raw_p = ev_row["payload"]
                payload = _json.loads(raw_p) if isinstance(raw_p, str) else (raw_p or {})
                reg = payload.get("registro") or {}
                if reg.get("idempotency_key") == idempotency_key:
                    return dict(reg)
            return None

    def verificar_dispositivo_conhecido(self, colaborador_id: int, device_id: str) -> bool:
        with self._session(write=False) as (conn, _):
            c = conn.cursor()
            c.execute("""
            SELECT 1 FROM marcacoes 
            WHERE colaborador_id = ? AND device_id = ? 
            LIMIT 1
            """, (colaborador_id, device_id))
            return c.fetchone() is not None

    def buscar_ultima_marcacao_colaborador(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            c = conn.cursor()
            c.execute("""
            SELECT nsr, data_hora_marcacao, data_hora_gravacao FROM marcacoes 
            WHERE colaborador_id = ? ORDER BY nsr DESC LIMIT 1
            """, (colaborador_id,))
            row = c.fetchone()
            best = dict(row) if row else None

            import json as _json
            c.execute("""
            SELECT payload FROM event_store
            WHERE stream_id = 'rep_p-global' AND aggregate_id = ? AND event_type = 'MarcacaoRegistrada'
            ORDER BY version DESC LIMIT 1
            """, (str(colaborador_id),))
            ev_row = c.fetchone()
            if ev_row:
                raw_p = ev_row["payload"]
                payload = _json.loads(raw_p) if isinstance(raw_p, str) else (raw_p or {})
                reg = payload.get("registro") or {}
                if reg and (best is None or int(reg.get("nsr", 0)) > int(best.get("nsr", 0))):
                    best = {
                        "nsr": reg.get("nsr"),
                        "data_hora_marcacao": reg.get("data_hora_marcacao"),
                        "data_hora_gravacao": reg.get("data_hora_gravacao"),
                    }
            return best

    def executar_com_trava_nsr(self, operacao):
        from .unit_of_work import SqlUnitOfWork
        with SqlUnitOfWork(conn=self._conn, lock_mode="nsr") as uow:
            return operacao(uow.repo(SqlRepPRepository))

    def obter_ultimo_registro_cadeia(self) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            c = conn.cursor()
            c.execute("SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1")
            row = c.fetchone()
            best = dict(row) if row else None

            import json as _json
            c.execute("""
            SELECT payload FROM event_store
            WHERE stream_id = 'rep_p-global' AND event_type = 'MarcacaoRegistrada'
            ORDER BY version DESC LIMIT 1
            """)
            ev_row = c.fetchone()
            if ev_row:
                raw_p = ev_row["payload"]
                payload = _json.loads(raw_p) if isinstance(raw_p, str) else (raw_p or {})
                reg = payload.get("registro") or {}
                if reg and (best is None or int(reg.get("nsr", 0)) > int(best.get("nsr", 0))):
                    best = {
                        "nsr": reg.get("nsr"),
                        "hash_sha256": reg.get("hash_sha256"),
                    }
            return best

    def inserir_marcacao_oficial(
        self, registro: dict, justificativa_voluntaria: Optional[str] = None
    ) -> int:
        from ..core.events import DomainEvent
        from .sql_event_store import SqlEventStoreRepository

        with self._session(write=True) as (conn, _):
            c = conn.cursor()
            c.execute(
                "SELECT COALESCE(MAX(version), 0) AS max_v FROM event_store WHERE stream_id = 'rep_p-global'"
            )
            max_row = c.fetchone()
            expected_version = int(max_row["max_v"]) if max_row else 0
            next_version = expected_version + 1

            evento = DomainEvent(
                stream_id="rep_p-global",
                aggregate_type="rep_p",
                aggregate_id=str(registro["colaborador_id"]),
                version=next_version,
                event_type="MarcacaoRegistrada",
                payload={
                    "registro": registro,
                    "justificativa_voluntaria": justificativa_voluntaria,
                },
                metadata={"nsr": registro["nsr"]},
                ocorrido_em=datetime.now(timezone.utc),
            )
            es_repo = SqlEventStoreRepository(conn=conn)
            es_repo.append_to_stream("rep_p-global", [evento], expected_version=expected_version)

            c.execute(
                "SELECT id FROM event_store WHERE stream_id = 'rep_p-global' AND version = ?",
                (next_version,),
            )
            ev_row = c.fetchone()
            return int(ev_row["id"]) if ev_row else 0

    def _aplicar_projecao_na_conexao(
        self, conn, registro: dict, justificativa_voluntaria: Optional[str] = None, event_id: Optional[int] = None
    ) -> None:
        c = conn.cursor()
        c.execute("SELECT 1 FROM marcacoes WHERE nsr = ? LIMIT 1", (registro["nsr"],))
        if c.fetchone() is None:
            c.execute("""
            INSERT INTO marcacoes (
                nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
                tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
                distancia_sede_metros, foto_base64, reconhecimento_facial_score,
                hash_sha256, hash_anterior, idempotency_key, alerta_auditoria,
                marcador_monotonico, device_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                registro["nsr"],
                registro["colaborador_id"],
                registro["cpf"],
                registro["data_hora_marcacao"],
                registro["data_hora_gravacao"],
                registro["tipo_coletor"],
                registro["indicador_conexao"],
                registro["latitude"],
                registro["longitude"],
                registro["precisao_gps"],
                registro["distancia_sede_metros"],
                registro["foto_base64"],
                registro["reconhecimento_facial_score"],
                registro["hash_sha256"],
                registro["hash_anterior"],
                registro["idempotency_key"],
                registro["alerta_auditoria"],
                registro["marcador_monotonico"],
                registro["device_id"]
            ))

        if justificativa_voluntaria and str(justificativa_voluntaria).strip():
            c.execute("SELECT 1 FROM ajustes WHERE marcacao_id = ? LIMIT 1", (registro["nsr"],))
            if c.fetchone() is None:
                dt_marcacao = registro["data_hora_marcacao"]
                data_hoje = dt_marcacao[:10]
                hora_batida_str = dt_marcacao[11:16]
                c.execute("""
                INSERT INTO ajustes (
                    colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                    marcacao_id, justificativa, motivo_legal, status
                ) VALUES (?, ?, ?, 'INCLUSAO_PONTO', ?, ?, 'Observação voluntária do colaborador', 'PENDENTE')
                """, (
                    registro["colaborador_id"],
                    data_hoje,
                    hora_batida_str,
                    registro["nsr"],
                    str(justificativa_voluntaria).strip()
                ))

        if event_id is not None and event_id > 0:
            now_iso = datetime.now(timezone.utc).isoformat()
            c.execute("""
            INSERT INTO projection_watermarks (projection_name, last_event_id, last_nsr, updated_at)
            VALUES ('marcacoes', ?, ?, ?)
            ON CONFLICT(projection_name) DO UPDATE SET
                last_event_id = CASE
                    WHEN EXCLUDED.last_event_id > projection_watermarks.last_event_id THEN EXCLUDED.last_event_id
                    ELSE projection_watermarks.last_event_id
                END,
                last_nsr = CASE
                    WHEN EXCLUDED.last_nsr > projection_watermarks.last_nsr THEN EXCLUDED.last_nsr
                    ELSE projection_watermarks.last_nsr
                END,
                updated_at = EXCLUDED.updated_at
            """, (event_id, registro["nsr"], now_iso))

    def projetar_marcacao_isolada(
        self,
        registro: dict,
        justificativa_voluntaria: Optional[str] = None,
        event_id: Optional[int] = None,
    ) -> bool:
        from .unit_of_work import SqlUnitOfWork
        from ..services.error_reporter import registrar_erro_ponto

        try:
            with SqlUnitOfWork() as uow:
                self._aplicar_projecao_na_conexao(
                    uow.conn,
                    registro=registro,
                    justificativa_voluntaria=justificativa_voluntaria,
                    event_id=event_id,
                )
            return True
        except Exception as exc:
            registrar_erro_ponto(
                erro=exc,
                colaborador_id=registro.get("colaborador_id"),
                contexto={"etapa": "projecao_marcacao_isolada", "nsr": registro.get("nsr")},
            )
            return False

    def sincronizar_projecoes_pendentes(self) -> int:
        import json as _json
        from .unit_of_work import SqlUnitOfWork

        sincronizados = 0
        with self._session(write=False) as (conn, _):
            c = conn.cursor()
            c.execute(
                "SELECT last_event_id FROM projection_watermarks WHERE projection_name = 'marcacoes'"
            )
            wm_row = c.fetchone()
            last_event_id = int(wm_row["last_event_id"]) if wm_row else 0

            c.execute(
                """
                SELECT id, payload FROM event_store
                WHERE stream_id = 'rep_p-global' AND event_type = 'MarcacaoRegistrada' AND id > ?
                ORDER BY id ASC
                """,
                (last_event_id,),
            )
            pendentes = c.fetchall()

        for row in pendentes:
            raw_p = row["payload"]
            payload = _json.loads(raw_p) if isinstance(raw_p, str) else (raw_p or {})
            reg = payload.get("registro")
            if not reg:
                continue
            with SqlUnitOfWork() as uow:
                self._aplicar_projecao_na_conexao(
                    uow.conn,
                    registro=reg,
                    justificativa_voluntaria=payload.get("justificativa_voluntaria"),
                    event_id=int(row["id"]),
                )
            sincronizados += 1
        return sincronizados

    def inserir_marcacao(
        self, registro: dict, justificativa_voluntaria: Optional[str] = None
    ) -> None:
        c = self._get_conn().cursor()
        c.execute("""
        INSERT INTO marcacoes (
            nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
            tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
            distancia_sede_metros, foto_base64, reconhecimento_facial_score,
            hash_sha256, hash_anterior, idempotency_key, alerta_auditoria,
            marcador_monotonico, device_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            registro["nsr"],
            registro["colaborador_id"],
            registro["cpf"],
            registro["data_hora_marcacao"],
            registro["data_hora_gravacao"],
            registro["tipo_coletor"],
            registro["indicador_conexao"],
            registro["latitude"],
            registro["longitude"],
            registro["precisao_gps"],
            registro["distancia_sede_metros"],
            registro["foto_base64"],
            registro["reconhecimento_facial_score"],
            registro["hash_sha256"],
            registro["hash_anterior"],
            registro["idempotency_key"],
            registro["alerta_auditoria"],
            registro["marcador_monotonico"],
            registro["device_id"]
        ))

        if justificativa_voluntaria and justificativa_voluntaria.strip():
            dt_marcacao = registro["data_hora_marcacao"]
            data_hoje = dt_marcacao[:10]
            hora_batida_str = dt_marcacao[11:16]
            c.execute("""
            INSERT INTO ajustes (
                colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                marcacao_id, justificativa, motivo_legal, status
            ) VALUES (?, ?, ?, 'INCLUSAO_PONTO', ?, ?, 'Observação voluntária do colaborador', 'PENDENTE')
            """, (
                registro["colaborador_id"],
                data_hoje,
                hora_batida_str,
                registro["nsr"],
                justificativa_voluntaria.strip()
            ))

    def fechar(self) -> None:
        pass

    def listar_marcacoes(self, colaborador_id: Optional[int], limite: int) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if colaborador_id:
                c.execute("""
                SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                       m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                       m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                       m.alerta_auditoria, m.desconsiderada, (m.foto_base64 IS NOT NULL) as tem_foto,
                       c.nome as colaborador_nome, c.matricula, c.cpf
                FROM marcacoes m 
                JOIN colaboradores c ON m.colaborador_id = c.id
                WHERE m.colaborador_id = ?
                ORDER BY m.nsr DESC LIMIT ?
                """, (colaborador_id, limite))
            else:
                c.execute("""
                SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                       m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                       m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                       m.alerta_auditoria, m.desconsiderada, (m.foto_base64 IS NOT NULL) as tem_foto,
                       c.nome as colaborador_nome, c.matricula, c.cpf
                FROM marcacoes m 
                JOIN colaboradores c ON m.colaborador_id = c.id
                ORDER BY m.nsr DESC LIMIT ?
                """, (limite,))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_marcacao_por_id(self, marcacao_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
                SELECT m.*, c.nome as colaborador_nome, c.matricula, c.cpf as colaborador_cpf
                FROM marcacoes m
                JOIN colaboradores c ON m.colaborador_id = c.id
                WHERE m.id = ?
            """, (marcacao_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def listar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT nsr, data_hora_marcacao, tipo_coletor 
            FROM marcacoes 
            WHERE colaborador_id = ? AND data_hora_marcacao LIKE ? AND desconsiderada = 0
            ORDER BY nsr ASC
            """, (colaborador_id, f"{data_iso}%"))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def verificar_folga_compensatoria(self, colaborador_id: int, data_iso: str) -> bool:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT 1 FROM escalas_planejadas
            WHERE colaborador_id = ? AND data = ? AND tipo_dia = 'FOLGA_COMPENSATORIA'
            """, (colaborador_id, data_iso))
            return c.fetchone() is not None
        except Exception:
            return False
        finally:
            if _own:
                conn.close()

    def registrar_invalidacao_folga(self, colaborador_id: int, data_iso: str, novo_nsr: int) -> None:
        try:
            from .sql_event_store import SqlEventStoreRepository
            from .unit_of_work import SqlUnitOfWork
            from ..domains.escalas import invalidar_folga_por_comparecimento_dominio
            with SqlUnitOfWork() as uow:
                es_repo = uow.repo(SqlEventStoreRepository)
                proj_repo = uow.repo(SqlEscalasProjectionRepository)
                invalidar_folga_por_comparecimento_dominio(
                    colaborador_id=colaborador_id,
                    data_iso=data_iso,
                    novo_nsr=novo_nsr,
                    event_store=es_repo,
                    proj_repo=proj_repo,
                )
        except Exception:
            pass

    def inserir_credencial_offline(self, credencial: dict) -> None:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("""
        INSERT INTO credenciais_offline (id, colaborador_id, device_id, emitida_em, expira_em, revogada)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            credencial["id"],
            credencial["colaborador_id"],
            credencial["device_id"],
            credencial["emitida_em"],
            credencial["expira_em"],
            credencial.get("revogada", 0),
        ))
        conn.commit()

    def buscar_credencial_offline(self, credencial_id: str) -> Optional[dict]:
        conn = self._get_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM credenciais_offline WHERE id = ?", (credencial_id,))
        row = c.fetchone()
        return dict(row) if row else None

    def revogar_credenciais_offline(self, colaborador_id: int, device_id: Optional[str] = None) -> int:
        conn = self._get_conn()
        c = conn.cursor()
        if device_id:
            c.execute("""
            UPDATE credenciais_offline SET revogada = 1
            WHERE colaborador_id = ? AND device_id = ? AND revogada = 0
            """, (colaborador_id, device_id))
        else:
            c.execute("""
            UPDATE credenciais_offline SET revogada = 1
            WHERE colaborador_id = ? AND revogada = 0
            """, (colaborador_id,))
        conn.commit()
        return c.rowcount


class SqlCltRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `CltRepositoryPort`."""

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

    def listar_marcacoes_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if data_inicio and data_fim:
                dt_fim_obj = datetime.strptime(data_fim, "%Y-%m-%d").date() + timedelta(days=1)
                dt_fim_limite = f"{dt_fim_obj.strftime('%Y-%m-%d')} 12:00:00"
                c.execute("""
                SELECT * FROM marcacoes 
                WHERE colaborador_id = ? AND data_hora_marcacao >= ? AND data_hora_marcacao <= ?
                ORDER BY data_hora_marcacao ASC
                """, (colaborador_id, f"{data_inicio} 00:00:00", dt_fim_limite))
            else:
                c.execute("""
                SELECT * FROM marcacoes 
                WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
                ORDER BY data_hora_marcacao ASC
                """, (colaborador_id, f"{mes_ano}%"))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def listar_ajustes_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> List[dict]:
        from datetime import datetime, timedelta
        import calendar
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if data_inicio and data_fim:
                inicio_periodo = data_inicio
                fim_periodo = data_fim
                c.execute("""
                SELECT * FROM ajustes 
                WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ?
                """, (colaborador_id, inicio_periodo, fim_periodo))
            else:
                ano, mes = [int(x) for x in (mes_ano or "").split("-")]
                ultimo_dia = calendar.monthrange(ano, mes)[1]
                inicio_periodo = f"{mes_ano}-01"
                fim_periodo = f"{mes_ano}-{ultimo_dia:02d}"
                c.execute("""
                SELECT * FROM ajustes 
                WHERE colaborador_id = ? AND data_ajuste LIKE ?
                """, (colaborador_id, f"{mes_ano}%"))
            rows = [dict(r) for r in c.fetchall()]

            # Expande atestados multi-dia (`detalhes_atestado`) para cobrir todos os dias dentro da competência
            try:
                c.execute("""
                SELECT a.*, d.data_inicio, d.data_fim, d.horas_abono
                FROM ajustes a
                JOIN detalhes_atestado d ON d.ajuste_id = a.id
                WHERE a.colaborador_id = ? AND d.data_inicio <= ? AND d.data_fim >= ?
                """, (colaborador_id, fim_periodo, inicio_periodo))
                existentes = {(r.get("id"), r.get("data_ajuste")) for r in rows}
                dt_inicio_mes = datetime.strptime(inicio_periodo, "%Y-%m-%d").date()
                dt_fim_mes = datetime.strptime(fim_periodo, "%Y-%m-%d").date()
                for at in c.fetchall():
                    at_dict = dict(at)
                    di = max(datetime.strptime(at_dict["data_inicio"], "%Y-%m-%d").date(), dt_inicio_mes)
                    df = min(datetime.strptime(at_dict["data_fim"], "%Y-%m-%d").date(), dt_fim_mes)
                    cur_d = di
                    while cur_d <= df:
                        d_str = cur_d.strftime("%Y-%m-%d")
                        if (at_dict["id"], d_str) not in existentes:
                            clone = dict(at_dict)
                            clone["data_ajuste"] = d_str
                            rows.append(clone)
                            existentes.add((at_dict["id"], d_str))
                        cur_d += timedelta(days=1)
            except Exception:
                pass

            return rows
        finally:
            if _own:
                conn.close()

    def buscar_espelho_mensal(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT
                versao, status,
                assinado_colaborador, data_assinatura, ip_assinatura, hash_integridade_espelho,
                assinado_gestor, gestor_usuario_id, data_assinatura_gestor,
                ip_assinatura_gestor, hash_contra_assinatura,
                COALESCE(
                    status_assinatura,
                    CASE
                        WHEN COALESCE(assinado_gestor, 0) = 1 THEN 'HOMOLOGADO'
                        WHEN COALESCE(assinado_colaborador, 0) = 1 THEN 'AGUARDANDO_GESTOR'
                        ELSE 'AGUARDANDO_COLABORADOR'
                    END
                ) AS status_assinatura,
                motivo_contestacao
            FROM espelho_mensal
            WHERE colaborador_id = ? AND mes_ano = ?
            ORDER BY versao DESC
            """, (colaborador_id, mes_ano))
            rows = [dict(r) for r in c.fetchall()]
            if not rows:
                return None
            latest = dict(rows[0])
            latest["versoes"] = rows
            return latest
        finally:
            if _own:
                conn.close()

    def listar_datas_afastamento_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> dict:
        conn, _own = self._acquire_conn()
        try:
            if data_inicio and data_fim:
                inicio_periodo = data_inicio
                fim_periodo = data_fim
            else:
                ano, mes = [int(x) for x in (mes_ano or "").split("-")]
                ultimo_dia = calendar.monthrange(ano, mes)[1]
                inicio_periodo = f"{mes_ano}-01"
                fim_periodo = f"{mes_ano}-{ultimo_dia:02d}"

            dt_inicio_mes = datetime.strptime(inicio_periodo, "%Y-%m-%d").date()
            dt_fim_mes = datetime.strptime(fim_periodo, "%Y-%m-%d").date()

            datas_map: dict = {}
            c = conn.cursor()

            queries = [
                (
                    "FERIAS",
                    """
                    SELECT data_inicio, data_fim
                    FROM solicitacoes_ferias
                    WHERE colaborador_id = ? AND status = 'APROVADA' AND data_inicio <= ? AND data_fim >= ?
                    """,
                ),
                (
                    "ATESTADO",
                    """
                    SELECT d.data_inicio, d.data_fim
                    FROM detalhes_atestado d
                    JOIN ajustes a ON d.ajuste_id = a.id
                    WHERE a.colaborador_id = ? AND a.status = 'APROVADO' AND d.data_inicio <= ? AND d.data_fim >= ?
                    """,
                ),
            ]
            for tipo, sql in queries:
                c.execute(sql, (colaborador_id, fim_periodo, inicio_periodo))
                for row in c.fetchall():
                    r = dict(row)
                    di = max(datetime.strptime(str(r["data_inicio"])[:10], "%Y-%m-%d").date(), dt_inicio_mes)
                    df = min(datetime.strptime(str(r["data_fim"])[:10], "%Y-%m-%d").date(), dt_fim_mes)
                    cur = di
                    while cur <= df:
                        d_str = cur.strftime("%Y-%m-%d")
                        if d_str not in datas_map:
                            datas_map[d_str] = tipo
                        cur += timedelta(days=1)

            return datas_map
        finally:
            if _own:
                conn.close()


class SqlPtrpRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `PtrpRepositoryPort`."""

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


    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def inserir_ajuste(
        self, dados_ajuste: dict, desconsiderar_marcacao_id: Optional[int] = None
    ) -> int:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            INSERT INTO ajustes (
                colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, 
                marcacao_id, justificativa, motivo_legal, anexo_nome, 
                status, aprovado_por, aprovador_usuario_id, data_aprovacao
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                dados_ajuste["colaborador_id"],
                dados_ajuste["data_ajuste"],
                dados_ajuste["hora_ajuste"],
                dados_ajuste["tipo_ajuste"],
                dados_ajuste["marcacao_id"],
                dados_ajuste["justificativa"],
                dados_ajuste["motivo_legal"],
                dados_ajuste["anexo_nome"],
                dados_ajuste["status"],
                dados_ajuste["aprovado_por"],
                dados_ajuste["aprovador_usuario_id"],
                dados_ajuste["data_aprovacao"]
            ))
            ajuste_id = c.lastrowid

            if desconsiderar_marcacao_id:
                c.execute("""
                UPDATE marcacoes 
                SET desconsiderada = 1, motivo_desconsideracao = ? 
                WHERE id = ?
                """, (dados_ajuste["justificativa"], desconsiderar_marcacao_id))

            if _own:

                conn.commit()
            return ajuste_id
        finally:
            if _own:
                conn.close()

    def listar_ajustes(self, colaborador_id: Optional[int] = None) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if colaborador_id:
                c.execute("""
                SELECT a.*, c.nome as colaborador_nome, c.matricula 
                FROM ajustes a
                JOIN colaboradores c ON a.colaborador_id = c.id
                WHERE a.colaborador_id = ?
                ORDER BY a.id DESC
                """, (colaborador_id,))
            else:
                c.execute("""
                SELECT a.*, c.nome as colaborador_nome, c.matricula 
                FROM ajustes a
                JOIN colaboradores c ON a.colaborador_id = c.id
                ORDER BY a.id DESC
                """)
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_ajuste_por_id(self, ajuste_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT a.*, c.nome as colaborador_nome, c.matricula
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            WHERE a.id = ?
            """, (ajuste_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def atualizar_decisao_ajuste(
        self,
        ajuste_id: int,
        status: str,
        aprovado_por: str,
        aprovador_usuario_id: int,
        justificativa_decisao: str,
        data_aprovacao: str,
        desconsiderar_marcacao_id: Optional[int] = None,
        motivo_desconsideracao: Optional[str] = None
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            UPDATE ajustes 
            SET status = ?, 
                aprovado_por = ?, 
                aprovador_usuario_id = ?,
                justificativa_decisao = ?,
                data_aprovacao = ? 
            WHERE id = ?
            """, (status, aprovado_por, aprovador_usuario_id, justificativa_decisao, data_aprovacao, ajuste_id))

            if desconsiderar_marcacao_id:
                c.execute("""
                UPDATE marcacoes 
                SET desconsiderada = 1, motivo_desconsideracao = ? 
                WHERE id = ?
                """, (motivo_desconsideracao or justificativa_decisao, desconsiderar_marcacao_id))

            if _own:

                conn.commit()
        finally:
            if _own:
                conn.close()

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            return listar_liderados_gestor_sql(conn, role, colaborador_id)
        finally:
            if should_close:
                conn.close()

    def listar_ajustes_pendentes_equipe(self, liderados_ids: List[int]) -> List[dict]:
        if not liderados_ids:
            return []
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            placeholders = ",".join("?" for _ in liderados_ids)
            c.execute(f"""
            SELECT a.id, a.colaborador_id, a.data_ajuste, a.hora_ajuste, a.tipo_ajuste, 
                   a.justificativa, a.status, c.nome as colaborador_nome, c.cargo
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            WHERE a.status = 'PENDENTE' AND a.colaborador_id IN ({placeholders})
            ORDER BY a.id DESC
            """, liderados_ids)
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def contar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> int:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT COUNT(*) as qtd FROM marcacoes 
            WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
            """, (colaborador_id, f"{data_iso}%"))
            return c.fetchone()["qtd"]
        finally:
            if _own:
                conn.close()

    def listar_todos_colaboradores(self) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM colaboradores ORDER BY id ASC")
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def salvar_fechamento_competencia(
        self,
        mes_ano: str,
        versao_atual: int,
        fechado_em: str,
        fechado_por: str,
        espelhos_calculados: List[dict]
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT id FROM competencias WHERE mes_ano = ?", (mes_ano,))
            comp = c.fetchone()
            if comp:
                c.execute("""
                UPDATE competencias 
                SET status = 'FECHADO', fechado_em = ?, fechado_por = ?
                WHERE mes_ano = ?
                """, (fechado_em, fechado_por, mes_ano))
            else:
                c.execute("""
                INSERT INTO competencias (mes_ano, status, versao_atual, fechado_em, fechado_por)
                VALUES (?, 'FECHADO', ?, ?, ?)
                """, (mes_ano, versao_atual, fechado_em, fechado_por))

            for esp in espelhos_calculados:
                cid = esp["colaborador_id"]
                tot = esp["totais"]
                c.execute("""
                SELECT id FROM espelho_mensal 
                WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
                """, (cid, mes_ano, versao_atual))
                esp_row = c.fetchone()

                if esp_row:
                    c.execute("""
                    UPDATE espelho_mensal 
                    SET total_horas_trabalhadas = ?,
                        total_horas_extras_50 = ?,
                        total_horas_extras_100 = ?,
                        total_adicional_noturno = ?,
                        saldo_mes_minutos = ?,
                        status = 'FECHADO'
                    WHERE id = ?
                    """, (
                        tot["trabalhado_formatado"],
                        tot["he_50_formatado"],
                        tot["he_100_formatado"],
                        tot["noturno_formatado"],
                        tot["saldo_banco_minutos"],
                        esp_row["id"]
                    ))
                else:
                    c.execute("""
                    INSERT INTO espelho_mensal (
                        colaborador_id, mes_ano, versao,
                        total_horas_trabalhadas, total_horas_extras_50,
                        total_horas_extras_100, total_adicional_noturno,
                        saldo_mes_minutos, assinado_colaborador, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'FECHADO')
                    """, (
                        cid, mes_ano, versao_atual,
                        tot["trabalhado_formatado"],
                        tot["he_50_formatado"],
                        tot["he_100_formatado"],
                        tot["noturno_formatado"],
                        tot["saldo_banco_minutos"]
                    ))

            if _own:

                conn.commit()
        finally:
            if _own:
                conn.close()

    def salvar_reabertura_competencia(
        self,
        mes_ano: str,
        nova_versao: int,
        reaberto_em: str,
        reaberto_por: str,
        motivo: str
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            UPDATE competencias 
            SET status = 'ABERTO', 
                versao_atual = ?, 
                reaberto_em = ?, 
                reaberto_por = ?,
                motivo_reabertura = ?
            WHERE mes_ano = ?
            """, (nova_versao, reaberto_em, reaberto_por, motivo, mes_ano))

            c.execute("SELECT id FROM colaboradores ORDER BY id ASC")
            colaboradores_ids = [r["id"] for r in c.fetchall()]

            for cid in colaboradores_ids:
                c.execute("""
                SELECT id FROM espelho_mensal 
                WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
                """, (cid, mes_ano, nova_versao))
                if not c.fetchone():
                    c.execute("""
                    INSERT INTO espelho_mensal (
                        colaborador_id, mes_ano, versao, assinado_colaborador, status
                    ) VALUES (?, ?, ?, 0, 'ABERTO')
                    """, (cid, mes_ano, nova_versao))

            if _own:

                conn.commit()
        finally:
            if _own:
                conn.close()

    def listar_historico_espelhos_competencia(self, mes_ano: str) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT e.*, c.nome as colaborador_nome 
            FROM espelho_mensal e
            JOIN colaboradores c ON e.colaborador_id = c.id
            WHERE e.mes_ano = ?
            ORDER BY e.colaborador_id ASC, e.versao ASC
            """, (mes_ano,))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_ultimo_espelho_colaborador(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT status, versao, COALESCE(status_assinatura, 'AGUARDANDO_COLABORADOR') AS status_assinatura
            FROM espelho_mensal
            WHERE colaborador_id = ? AND mes_ano = ?
            ORDER BY versao DESC LIMIT 1
            """, (colaborador_id, mes_ano))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def salvar_assinatura_espelho(
        self,
        colaborador_id: int,
        mes_ano: str,
        versao: int,
        data_assinatura: str,
        ip_assinatura: str,
        hash_espelho: str
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT id FROM espelho_mensal 
            WHERE colaborador_id = ? AND mes_ano = ? AND versao = ?
            """, (colaborador_id, mes_ano, versao))
            existente = c.fetchone()

            if existente:
                c.execute("""
                UPDATE espelho_mensal 
                SET assinado_colaborador = 1,
                    data_assinatura = ?,
                    ip_assinatura = ?,
                    hash_integridade_espelho = ?,
                    status_assinatura = CASE WHEN COALESCE(assinado_gestor, 0) = 1 THEN 'HOMOLOGADO' ELSE 'AGUARDANDO_GESTOR' END,
                    motivo_contestacao = NULL,
                    status = 'FECHADO'
                WHERE id = ?
                """, (data_assinatura, ip_assinatura, hash_espelho, existente["id"]))
            else:
                c.execute("""
                INSERT INTO espelho_mensal (
                    colaborador_id, mes_ano, versao, 
                    assinado_colaborador, data_assinatura, ip_assinatura, 
                    hash_integridade_espelho, status_assinatura, status
                ) VALUES (?, ?, ?, 1, ?, ?, ?, 'AGUARDANDO_GESTOR', 'FECHADO')
                """, (colaborador_id, mes_ano, versao, data_assinatura, ip_assinatura, hash_espelho))

            if _own:

                conn.commit()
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
        ip_origem: str = "127.0.0.1"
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


class SqlFiscalRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `FiscalRepositoryPort`."""

    def __init__(self, conn=None):
        self._conn = conn
        self._in_tx = False


    def listar_todas_marcacoes_ordenadas(self) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
            SELECT nsr, cpf, data_hora_marcacao, data_hora_gravacao,
                   tipo_coletor, indicador_conexao, hash_sha256, hash_anterior
            FROM marcacoes
            ORDER BY nsr ASC
            """)
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def obter_empresa_padrao(self) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM empresas LIMIT 1")
            row = c.fetchone()
            return dict(row) if row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}
        finally:
            if _own:
                conn.close()

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM empresas WHERE id = ?", (empresa_id,))
            row = c.fetchone()
            if not row:
                c.execute("SELECT * FROM empresas LIMIT 1")
                row = c.fetchone()
            return dict(row) if row else {"id": empresa_id, "razao_social": "EMPRESA PADRÃO", "cnpj": "00.000.000/0001-00"}
        finally:
            if _own:
                conn.close()

    def listar_marcacoes_intervalo(
        self,
        data_inicio: Optional[str],
        data_fim: Optional[str],
        colaborador_id: Optional[int] = None
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            query = "SELECT * FROM marcacoes WHERE 1=1"
            params = []
            if colaborador_id is not None:
                query += " AND colaborador_id = ?"
                params.append(colaborador_id)
            if data_inicio:
                query += " AND substr(data_hora_marcacao, 1, 10) >= ?"
                params.append(data_inicio)
            if data_fim:
                query += " AND substr(data_hora_marcacao, 1, 10) <= ?"
                params.append(data_fim)
            query += " ORDER BY nsr ASC"
            c.execute(query, params)
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def listar_colaboradores_fiscal(
        self,
        role: str,
        usuario_colaborador_id: Optional[int],
        filtro_colaborador_id: Optional[int] = None,
        empresa_id: Optional[int] = None
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if filtro_colaborador_id is not None:
                c.execute("SELECT * FROM colaboradores WHERE id = ?", (filtro_colaborador_id,))
            elif empresa_id is not None:
                if role == "admin":
                    c.execute("SELECT * FROM colaboradores WHERE empresa_id = ? ORDER BY nome ASC", (empresa_id,))
                else:
                    c.execute(
                        "SELECT * FROM colaboradores WHERE empresa_id = ? AND (gestor_id = ? OR id = ?) ORDER BY nome ASC",
                        (empresa_id, usuario_colaborador_id, usuario_colaborador_id)
                    )
            else:
                if role == "admin":
                    c.execute("SELECT * FROM colaboradores ORDER BY id ASC")
                else:
                    c.execute(
                        "SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY id ASC",
                        (usuario_colaborador_id, usuario_colaborador_id)
                    )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def listar_ajustes_intervalo(
        self,
        colaborador_id: int,
        data_inicio: str,
        data_fim: str,
        apenas_inclusao: Optional[bool] = None
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if apenas_inclusao is True:
                c.execute("""
                SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, aprovado_por, status, data_aprovacao
                FROM ajustes
                WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste = 'INCLUSAO_PONTO'
                ORDER BY data_ajuste ASC, hora_ajuste ASC
                """, (colaborador_id, data_inicio, data_fim))
            elif apenas_inclusao is False:
                c.execute("""
                SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, motivo_legal, anexo_nome, aprovado_por, status, data_aprovacao
                FROM ajustes
                WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste != 'INCLUSAO_PONTO'
                ORDER BY data_ajuste ASC
                """, (colaborador_id, data_inicio, data_fim))
            else:
                c.execute("""
                SELECT * FROM ajustes
                WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ?
                ORDER BY data_ajuste ASC
                """, (colaborador_id, data_inicio, data_fim))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        return SqlPtrpRepository().obter_competencia(mes_ano)

    def listar_rubricas_empresa(self, empresa_id: int) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM rubricas_folha WHERE empresa_id = ?", (empresa_id,))
            return {r["tipo_evento"]: dict(r) for r in c.fetchall()}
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
        ip_origem: str = "127.0.0.1"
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


class SqlEscalasProjectionRepository(SqlRepositoryBase):
    """
    Implementação SQL concreta de `EscalasProjectionPort` (TASK-085 / ADR-006).
    Gerencia as projeções de leitura CQRS (`escalas_planejadas`, `solicitacoes_escala`)
    e o cadastro estático de `turnos_trabalho`.
    """

    def __init__(self, conn=None):
        self._conn = conn


    def obter_turnos(self, empresa_id: Optional[int] = None) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            if empresa_id is not None:
                c.execute(
                    "SELECT * FROM turnos_trabalho WHERE empresa_id = ? AND ativo = 1 ORDER BY horario_inicio",
                    (empresa_id,)
                )
            else:
                c.execute(
                    "SELECT * FROM turnos_trabalho WHERE ativo = 1 ORDER BY horario_inicio"
                )
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_turno_por_id(self, turno_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM turnos_trabalho WHERE id = ?", (turno_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def salvar_turno(self, turno_data: dict) -> int:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            if turno_data.get("id"):
                c.execute("""
                    UPDATE turnos_trabalho SET
                        nome = ?, horario_inicio = ?, horario_fim = ?, duracao_minutos = ?,
                        intervalo_minutos = ?, quorum_minimo = ?, cor_identificadora = ?, ativo = ?
                    WHERE id = ?
                """, (
                    turno_data["nome"], turno_data["horario_inicio"], turno_data["horario_fim"],
                    turno_data.get("duracao_minutos", 480), turno_data.get("intervalo_minutos", 60),
                    turno_data.get("quorum_minimo", 4), turno_data.get("cor_identificadora", "#17352A"),
                    turno_data.get("ativo", 1), turno_data["id"]
                ))
                if should_close:
                    conn.commit()
                return turno_data["id"]
            else:
                c.execute("""
                    INSERT INTO turnos_trabalho (
                        empresa_id, nome, horario_inicio, horario_fim, duracao_minutos,
                        intervalo_minutos, quorum_minimo, cor_identificadora, ativo
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    turno_data["empresa_id"], turno_data["nome"], turno_data["horario_inicio"],
                    turno_data["horario_fim"], turno_data.get("duracao_minutos", 480),
                    turno_data.get("intervalo_minutos", 60), turno_data.get("quorum_minimo", 4),
                    turno_data.get("cor_identificadora", "#17352A"), turno_data.get("ativo", 1)
                ))
                if should_close:
                    conn.commit()
                return int(c.lastrowid or 0)
        finally:
            if should_close:
                conn.close()

    def obter_grade_mes(
        self, mes_ano: str, empresa_id: Optional[int] = None, turno_id: Optional[int] = None
    ) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            prefixo = f"{mes_ano}%"
            query = """
                SELECT e.*, c.nome as colaborador_nome, c.matricula, c.departamento,
                       t.nome as turno_nome, t.horario_inicio, t.horario_fim,
                       t.quorum_minimo, t.cor_identificadora
                FROM escalas_planejadas e
                JOIN colaboradores c ON c.id = e.colaborador_id
                JOIN turnos_trabalho t ON t.id = e.turno_id
                WHERE e.data LIKE ?
            """
            params: list[Any] = [prefixo]
            if empresa_id is not None:
                query += " AND c.empresa_id = ?"
                params.append(empresa_id)
            if turno_id is not None:
                query += " AND e.turno_id = ?"
                params.append(turno_id)
            query += " ORDER BY e.data, t.horario_inicio"
            c.execute(query, tuple(params))
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_escalas_colaborador(
        self, colaborador_id: int, data_inicio: str, data_fim: str
    ) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
                SELECT e.*, t.nome as turno_nome, t.horario_inicio, t.horario_fim, t.quorum_minimo
                FROM escalas_planejadas e
                JOIN turnos_trabalho t ON t.id = e.turno_id
                WHERE e.colaborador_id = ? AND e.data >= ? AND e.data <= ?
                ORDER BY e.data
            """, (colaborador_id, data_inicio, data_fim))
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_solicitacoes(
        self, empresa_id: int, status: Optional[str] = None, colaborador_id: Optional[int] = None
    ) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            query = """
                SELECT s.*, c.nome as colaborador_nome, c.matricula, c.departamento,
                       t.nome as turno_nome, t.horario_inicio, t.horario_fim,
                       sub.nome as substituto_nome
                FROM solicitacoes_escala s
                JOIN colaboradores c ON c.id = s.colaborador_id
                JOIN turnos_trabalho t ON t.id = s.turno_solicitado_id
                LEFT JOIN colaboradores sub ON sub.id = s.substituto_id
                WHERE c.empresa_id = ?
            """
            params: list = [empresa_id]
            if status:
                query += " AND s.status = ?"
                params.append(status)
            if colaborador_id:
                query += " AND s.colaborador_id = ?"
                params.append(colaborador_id)
            query += " ORDER BY s.data_solicitada DESC, s.id DESC"
            c.execute(query, tuple(params))
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def obter_solicitacao_por_id(self, solicitacao_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("""
                SELECT s.*, c.nome as colaborador_nome, c.empresa_id,
                       t.nome as turno_nome, t.horario_inicio, t.horario_fim
                FROM solicitacoes_escala s
                JOIN colaboradores c ON c.id = s.colaborador_id
                JOIN turnos_trabalho t ON t.id = s.turno_solicitado_id
                WHERE s.id = ?
            """, (solicitacao_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def projetar_evento_escala(self, event_type: Any, payload: Optional[dict] = None, version: int = 1) -> None:
        if hasattr(event_type, "event_type") and hasattr(event_type, "payload"):
            actual_payload = event_type.payload
            actual_version = getattr(event_type, "version", 1)
            actual_type = event_type.event_type
        else:
            actual_type = str(event_type)
            actual_payload = payload or {}
            actual_version = version

        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            now_iso = datetime.now().isoformat()
            if actual_type == "SolicitacaoEscalaSubmetida":
                solic_id_raw = actual_payload.get("solicitacao_id")
                solic_id = int(solic_id_raw) if str(solic_id_raw).isdigit() else None
                if solic_id:
                    c.execute("""
                        INSERT INTO solicitacoes_escala (
                            id, colaborador_id, tipo_solicitacao, data_solicitada, turno_solicitado_id,
                            motivo, status, stream_version, criado_em
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        solic_id, actual_payload["colaborador_id"], actual_payload["tipo_solicitacao"],
                        actual_payload["data_solicitada"], actual_payload["turno_solicitado_id"],
                        actual_payload["motivo"], actual_payload.get("status", "PENDENTE"), actual_version, now_iso
                    ))
                else:
                    c.execute("""
                        INSERT INTO solicitacoes_escala (
                            colaborador_id, tipo_solicitacao, data_solicitada, turno_solicitado_id,
                            motivo, status, stream_version, criado_em
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        actual_payload["colaborador_id"], actual_payload["tipo_solicitacao"],
                        actual_payload["data_solicitada"], actual_payload["turno_solicitado_id"],
                        actual_payload["motivo"], actual_payload.get("status", "PENDENTE"), actual_version, now_iso
                    ))
                if should_close:
                    conn.commit()

            elif actual_type == "SolicitacaoEscalaHomologada":
                solic_id = int(actual_payload["solicitacao_id"])
                c.execute("""
                    UPDATE solicitacoes_escala SET
                        status = 'APROVADO',
                        substituto_id = ?,
                        data_folga_compensatoria = ?,
                        aprovado_por_usuario_id = ?,
                        aprovado_em = ?,
                        justificativa_decisao = ?,
                        stream_version = ?
                    WHERE id = ?
                """, (
                    actual_payload.get("substituto_id"),
                    actual_payload.get("data_folga_compensatoria"),
                    actual_payload.get("aprovado_por_usuario_id"),
                    actual_payload.get("aprovado_em", now_iso),
                    actual_payload.get("justificativa_decisao"),
                    actual_version,
                    solic_id
                ))
                if should_close:
                    conn.commit()

            elif actual_type == "SolicitacaoEscalaRecusada":
                solic_id = int(actual_payload["solicitacao_id"])
                c.execute("""
                    UPDATE solicitacoes_escala SET
                        status = 'RECUSADO',
                        aprovado_por_usuario_id = ?,
                        aprovado_em = ?,
                        justificativa_decisao = ?,
                        stream_version = ?
                    WHERE id = ?
                """, (
                    actual_payload.get("aprovado_por_usuario_id"),
                    actual_payload.get("aprovado_em", now_iso),
                    actual_payload.get("justificativa_decisao"),
                    actual_version,
                    solic_id
                ))
                if should_close:
                    conn.commit()

            elif actual_type in ("EscalaDiariaAtribuida", "FolgaCompensatoriaAgendada", "PlantaoEmergencialAlocado"):
                colab_id = actual_payload["colaborador_id"]
                data_str = actual_payload["data"]
                turno_id = actual_payload["turno_id"]
                tipo_dia = actual_payload["tipo_dia"]
                inicio_p = actual_payload["inicio_previsto"]
                fim_p = actual_payload["fim_previsto"]
                origem = actual_payload.get("origem_escala", "GRADE_REGULAR")
                solic_origem = actual_payload.get("solicitacao_origem_id")

                c.execute(
                    "SELECT id FROM escalas_planejadas WHERE colaborador_id = ? AND data = ?",
                    (colab_id, data_str)
                )
                row = c.fetchone()
                if row:
                    c.execute("""
                        UPDATE escalas_planejadas SET
                            turno_id = ?, inicio_previsto = ?, fim_previsto = ?,
                            tipo_dia = ?, origem_escala = ?, solicitacao_origem_id = ?,
                            stream_version = ?, atualizado_em = ?
                        WHERE id = ?
                    """, (
                        turno_id, inicio_p, fim_p, tipo_dia, origem,
                        solic_origem, version, now_iso, row["id"]
                    ))
                else:
                    c.execute("""
                        INSERT INTO escalas_planejadas (
                            colaborador_id, turno_id, data, inicio_previsto, fim_previsto,
                            tipo_dia, origem_escala, solicitacao_origem_id, stream_version,
                            publicada, atualizado_em
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """, (
                        colab_id, turno_id, data_str, inicio_p, fim_p,
                        tipo_dia, origem, solic_origem, version, now_iso
                    ))
                if should_close:
                    conn.commit()
        finally:
            if should_close:
                conn.close()



