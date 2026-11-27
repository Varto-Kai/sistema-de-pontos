"""
Camada Interface Adapters — Gateways / Repositórios SQL Concretos (`backend/repositories/`).

Implementa os contratos `typing.Protocol` definidos em `backend/core/ports.py`
utilizando SQLAlchemy Core nativo sobre PostgreSQL (`backend/database.py` / ADR-008).
"""
import calendar
import json as _json
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional

from sqlalchemy import bindparam, text

from .base import SqlRepositoryBase
from .shared_queries import (
    buscar_colaborador_por_id_sql,
    listar_liderados_gestor_sql,
    registrar_auditoria_lgpd_sql,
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
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT u.*, c.nome AS colaborador_nome, c.matricula, c.cargo, c.gestor_id
                    FROM usuarios u
                    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                    WHERE u.id = :user_id
                """),
                {"user_id": user_id},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_usuario_por_email(self, email: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT u.*, c.nome AS colaborador_nome, c.matricula, c.cargo, c.gestor_id
                    FROM usuarios u
                    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                    WHERE LOWER(u.email) = :email AND u.ativo = 1
                """),
                {"email": email.lower().strip()},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT c.*, e.razao_social AS empresa_nome
                    FROM colaboradores c
                    LEFT JOIN empresas e ON c.empresa_id = e.id
                    WHERE c.id = :colaborador_id
                """),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            return dict(row) if row else None

    def registrar_consentimento_lgpd(
        self, usuario_id: int, versao_termo: str, ip_origem: str, aceito_em: str
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO termos_consentimento_lgpd (usuario_id, versao_termo, conteudo_resumo, ip_origem, aceito_em)
                    VALUES (
                        :usuario_id,
                        :versao_termo,
                        'Termo de Ciência de Coleta de Ponto e Biometria Facial para Fins Trabalhistas (Art. 7, II e Art. 11, II, a da LGPD)',
                        :ip_origem,
                        :aceito_em
                    )
                """),
                {
                    "usuario_id": usuario_id,
                    "versao_termo": versao_termo,
                    "ip_origem": ip_origem,
                    "aceito_em": aceito_em,
                },
            )
            conn.execute(
                text("""
                    UPDATE usuarios
                    SET termo_lgpd_aceito = 1, termo_lgpd_data = :aceito_em
                    WHERE id = :usuario_id
                """),
                {"aceito_em": aceito_em, "usuario_id": usuario_id},
            )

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
        with self._session(write=False) as (conn, _):
            rows = conn.execute(text("SELECT * FROM auditoria_lgpd ORDER BY id DESC")).mappings().all()
            return [dict(r) for r in rows]

    def obter_contadores_sistema(self) -> dict:
        with self._session(write=False) as (conn, _):
            tot_marcacoes = int(conn.execute(text("SELECT COUNT(*) FROM marcacoes")).scalar_one())
            tot_colaboradores = int(conn.execute(text("SELECT COUNT(*) FROM colaboradores")).scalar_one())
            tot_ajustes = int(conn.execute(text("SELECT COUNT(*) FROM ajustes WHERE status = 'PENDENTE'")).scalar_one())
            return {
                "total_colaboradores": tot_colaboradores,
                "total_marcacoes": tot_marcacoes,
                "ajustes_pendentes": tot_ajustes,
            }

    def obter_empresa_padrao(self) -> dict:
        with self._session(write=False) as (conn, _):
            row = conn.execute(text("SELECT * FROM empresas ORDER BY id ASC LIMIT 1")).mappings().first()
            return dict(row) if row else {}

    def listar_colaboradores_visiveis(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if role == "admin":
                rows = conn.execute(text("SELECT * FROM colaboradores ORDER BY nome")).mappings().all()
            elif role == "gestor":
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE gestor_id = :cid OR id = :cid ORDER BY nome"),
                    {"cid": colaborador_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE id = :cid"),
                    {"cid": colaborador_id},
                ).mappings().all()
            return [dict(r) for r in rows]

    def criar_convite(self, convite_data: dict) -> int:
        with self._session(write=True) as (conn, _):
            return int(
                conn.execute(
                    text("""
                        INSERT INTO convites_usuario (
                            token_hash, email, role, colaborador_id, expira_em, criado_em, revogado, criado_por_usuario_id
                        ) VALUES (
                            :token_hash, :email, :role, :colaborador_id, :expira_em, :criado_em, :revogado, :criado_por_usuario_id
                        )
                        RETURNING id
                    """),
                    {
                        "token_hash": convite_data["token_hash"],
                        "email": convite_data["email"].lower().strip(),
                        "role": convite_data["role"],
                        "colaborador_id": convite_data.get("colaborador_id"),
                        "expira_em": convite_data["expira_em"],
                        "criado_em": convite_data["criado_em"],
                        "revogado": convite_data.get("revogado", 0),
                        "criado_por_usuario_id": convite_data.get("criado_por_usuario_id"),
                    },
                ).scalar_one()
            )

    def buscar_convite_por_id(self, convite_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT cv.*, c.nome AS colaborador_nome, c.matricula, c.cargo, e.razao_social AS empresa_nome
                    FROM convites_usuario cv
                    LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
                    LEFT JOIN empresas e ON c.empresa_id = e.id
                    WHERE cv.id = :convite_id
                """),
                {"convite_id": convite_id},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_convite_por_hash(self, token_hash: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT cv.*, c.nome AS colaborador_nome, c.matricula, c.cargo, e.razao_social AS empresa_nome
                    FROM convites_usuario cv
                    LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
                    LEFT JOIN empresas e ON c.empresa_id = e.id
                    WHERE cv.token_hash = :token_hash
                """),
                {"token_hash": token_hash},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_ultimo_convite_por_email(self, email: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT cv.*, c.nome AS colaborador_nome, c.matricula, c.cargo, e.razao_social AS empresa_nome
                    FROM convites_usuario cv
                    LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
                    LEFT JOIN empresas e ON c.empresa_id = e.id
                    WHERE LOWER(cv.email) = :email
                    ORDER BY cv.id DESC LIMIT 1
                """),
                {"email": email.lower().strip()},
            ).mappings().first()
            return dict(row) if row else None

    def revogar_convites_por_email(self, email: str) -> int:
        with self._session(write=True) as (conn, _):
            res = conn.execute(
                text("""
                    UPDATE convites_usuario
                    SET revogado = 1
                    WHERE LOWER(email) = :email AND usado_em IS NULL AND revogado = 0
                """),
                {"email": email.lower().strip()},
            )
            return int(res.rowcount or 0)

    def marcar_convite_usado(self, convite_id: int, usado_em: Optional[str] = None) -> None:
        ts = usado_em or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE convites_usuario SET usado_em = :usado_em WHERE id = :convite_id"),
                {"usado_em": ts, "convite_id": convite_id},
            )

    def listar_convites(
        self, status: Optional[str] = None, limit: int = 50, offset: int = 0
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = [
                dict(r)
                for r in conn.execute(
                    text("""
                        SELECT cv.*, c.nome AS colaborador_nome, c.matricula, c.cargo
                        FROM convites_usuario cv
                        LEFT JOIN colaboradores c ON cv.colaborador_id = c.id
                        ORDER BY cv.id DESC
                    """)
                ).mappings().all()
            ]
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

    def contar_usuarios_ativos(self) -> int:
        with self._session(write=False) as (conn, _):
            return int(conn.execute(text("SELECT COUNT(*) FROM usuarios WHERE ativo = 1")).scalar_one())

    def contar_admins_ativos(self) -> int:
        with self._session(write=False) as (conn, _):
            return int(conn.execute(text("SELECT COUNT(*) FROM usuarios WHERE role = 'admin' AND ativo = 1")).scalar_one())

    def contar_convites_por_email(self, email: str) -> int:
        with self._session(write=False) as (conn, _):
            return int(
                conn.execute(
                    text("SELECT COUNT(*) FROM convites_usuario WHERE LOWER(email) = :email"),
                    {"email": email.lower().strip()},
                ).scalar_one()
            )

    def criar_ou_ativar_usuario_onboarding(self, user_data: dict) -> dict:
        with self._session(write=True) as (conn, _):
            email_norm = user_data["email"].lower().strip()
            existing = conn.execute(
                text("SELECT * FROM usuarios WHERE LOWER(email) = :email"),
                {"email": email_norm},
            ).mappings().first()
            now_str = user_data.get("criado_em") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            versao_termo = user_data.get("termo_lgpd_versao", "1.0-2026")
            ip_origem = user_data.get("ip_origem", "127.0.0.1")

            if existing:
                user_id = int(existing["id"])
                conn.execute(
                    text("""
                        UPDATE usuarios
                        SET senha_hash = :senha_hash,
                            role = :role,
                            colaborador_id = COALESCE(:colaborador_id, colaborador_id),
                            ativo = 1,
                            termo_lgpd_aceito = 1,
                            termo_lgpd_data = :termo_lgpd_data
                        WHERE id = :user_id
                    """),
                    {
                        "senha_hash": user_data["senha_hash"],
                        "role": user_data["role"],
                        "colaborador_id": user_data.get("colaborador_id"),
                        "termo_lgpd_data": now_str,
                        "user_id": user_id,
                    },
                )
            else:
                user_id = int(
                    conn.execute(
                        text("""
                            INSERT INTO usuarios (
                                colaborador_id, email, senha_hash, role, ativo, termo_lgpd_aceito, termo_lgpd_data, criado_em
                            ) VALUES (
                                :colaborador_id, :email, :senha_hash, :role, 1, 1, :termo_lgpd_data, :criado_em
                            )
                            RETURNING id
                        """),
                        {
                            "colaborador_id": user_data.get("colaborador_id"),
                            "email": email_norm,
                            "senha_hash": user_data["senha_hash"],
                            "role": user_data["role"],
                            "termo_lgpd_data": now_str,
                            "criado_em": now_str,
                        },
                    ).scalar_one()
                )

            conn.execute(
                text("""
                    INSERT INTO termos_consentimento_lgpd (usuario_id, versao_termo, conteudo_resumo, ip_origem, aceito_em)
                    VALUES (
                        :usuario_id,
                        :versao_termo,
                        'Termo de Ciência de Coleta de Ponto e Biometria Facial para Fins Trabalhistas (Art. 7, II e Art. 11, II, a da LGPD)',
                        :ip_origem,
                        :aceito_em
                    )
                """),
                {
                    "usuario_id": user_id,
                    "versao_termo": versao_termo,
                    "ip_origem": ip_origem,
                    "aceito_em": now_str,
                },
            )

            row = conn.execute(
                text("""
                    SELECT u.*, c.nome AS colaborador_nome, c.matricula, c.cargo, c.gestor_id
                    FROM usuarios u
                    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                    WHERE u.id = :user_id
                """),
                {"user_id": user_id},
            ).mappings().first()
            return dict(row) if row else {}

    def atualizar_role_usuario(self, user_id: int, nova_role: str) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE usuarios SET role = :nova_role WHERE id = :user_id"),
                {"nova_role": nova_role, "user_id": user_id},
            )

    def inativar_usuario(self, user_id: int) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE usuarios SET ativo = 0, token_version = COALESCE(token_version, 1) + 1 WHERE id = :user_id"),
                {"user_id": user_id},
            )

    def listar_usuarios(self) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT u.id, u.email, u.role, u.ativo, u.colaborador_id, u.termo_lgpd_aceito, u.criado_em,
                           c.nome AS colaborador_nome, c.matricula, c.cargo
                    FROM usuarios u
                    LEFT JOIN colaboradores c ON u.colaborador_id = c.id
                    ORDER BY u.id ASC
                """)
            ).mappings().all()
            return [dict(r) for r in rows]

    def obter_configuracao(self, chave: str) -> Optional[str]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT valor FROM configuracoes_sistema WHERE chave = :chave"),
                {"chave": chave},
            ).mappings().first()
            return row["valor"] if row else None

    def salvar_configuracao(self, chave: str, valor: str) -> None:
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO configuracoes_sistema (chave, valor, atualizado_em)
                    VALUES (:chave, :valor, :atualizado_em)
                    ON CONFLICT (chave) DO UPDATE SET
                        valor = EXCLUDED.valor,
                        atualizado_em = EXCLUDED.atualizado_em
                """),
                {"chave": chave, "valor": valor, "atualizado_em": now_str},
            )

    def salvar_lote_convite(self, lote_data: dict) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO lotes_convite (id, total, enviados, falhas, status, criado_em, criado_por)
                    VALUES (:id, :total, :enviados, :falhas, :status, :criado_em, :criado_por)
                """),
                {
                    "id": lote_data["id"],
                    "total": lote_data["total"],
                    "enviados": lote_data.get("enviados", 0),
                    "falhas": lote_data.get("falhas", 0),
                    "status": lote_data.get("status", "processando"),
                    "criado_em": lote_data["criado_em"],
                    "criado_por": lote_data["criado_por"],
                },
            )

    def atualizar_progresso_lote_convite(
        self, lote_id: str, enviados: int, falhas: int, status: str
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE lotes_convite
                    SET enviados = :enviados, falhas = :falhas, status = :status
                    WHERE id = :lote_id
                """),
                {"enviados": enviados, "falhas": falhas, "status": status, "lote_id": lote_id},
            )

    def buscar_lote_convite(self, lote_id: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM lotes_convite WHERE id = :lote_id"),
                {"lote_id": lote_id},
            ).mappings().first()
            return dict(row) if row else None

    def incrementar_token_version(self, user_id: int) -> int:
        with self._session(write=True) as (conn, _):
            val = conn.execute(
                text("UPDATE usuarios SET token_version = COALESCE(token_version, 1) + 1 WHERE id = :user_id RETURNING token_version"),
                {"user_id": user_id},
            ).scalar()
            return int(val or 0)

    def atualizar_senha_e_revogar_sessoes(self, user_id: int, senha_hash: str) -> int:
        with self._session(write=True) as (conn, _):
            val = conn.execute(
                text("UPDATE usuarios SET senha_hash = :senha_hash, token_version = COALESCE(token_version, 1) + 1 WHERE id = :user_id RETURNING token_version"),
                {"senha_hash": senha_hash, "user_id": user_id},
            ).scalar()
            return int(val or 0)

    def criar_token_recuperacao_senha(self, token_data: dict) -> int:
        with self._session(write=True) as (conn, _):
            return int(
                conn.execute(
                    text("""
                        INSERT INTO tokens_recuperacao_senha (
                            usuario_id, email, token_hash, expira_em, criado_em, revogado, ip_solicitacao
                        ) VALUES (
                            :usuario_id, :email, :token_hash, :expira_em, :criado_em, :revogado, :ip_solicitacao
                        )
                        RETURNING id
                    """),
                    {
                        "usuario_id": token_data["usuario_id"],
                        "email": token_data["email"].lower().strip(),
                        "token_hash": token_data["token_hash"],
                        "expira_em": token_data["expira_em"],
                        "criado_em": token_data["criado_em"],
                        "revogado": token_data.get("revogado", 0),
                        "ip_solicitacao": token_data.get("ip_solicitacao"),
                    },
                ).scalar_one()
            )

    def buscar_token_recuperacao_por_hash(self, token_hash: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM tokens_recuperacao_senha WHERE token_hash = :token_hash"),
                {"token_hash": token_hash},
            ).mappings().first()
            return dict(row) if row else None

    def revogar_tokens_recuperacao_usuario(self, usuario_id: int) -> int:
        with self._session(write=True) as (conn, _):
            res = conn.execute(
                text("""
                    UPDATE tokens_recuperacao_senha
                    SET revogado = 1
                    WHERE usuario_id = :usuario_id AND usado_em IS NULL AND revogado = 0
                """),
                {"usuario_id": usuario_id},
            )
            return int(res.rowcount or 0)

    def marcar_token_recuperacao_usado(self, token_id: int, usado_em: Optional[str] = None) -> None:
        ts = usado_em or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE tokens_recuperacao_senha SET usado_em = :usado_em WHERE id = :token_id"),
                {"usado_em": ts, "token_id": token_id},
            )

    def consumir_token_e_atualizar_senha(
        self, token_id: int, user_id: int, senha_hash: str, usado_em: str
    ) -> Optional[int]:
        with self._session(write=True) as (conn, _):
            res = conn.execute(
                text("""
                    UPDATE tokens_recuperacao_senha
                    SET usado_em = :usado_em
                    WHERE id = :token_id AND usuario_id = :user_id AND usado_em IS NULL AND revogado = 0
                """),
                {"usado_em": usado_em, "token_id": token_id, "user_id": user_id},
            )
            if int(res.rowcount or 0) != 1:
                conn.rollback()
                return None

            val = conn.execute(
                text("UPDATE usuarios SET senha_hash = :senha_hash, token_version = COALESCE(token_version, 1) + 1 WHERE id = :user_id RETURNING token_version"),
                {"senha_hash": senha_hash, "user_id": user_id},
            ).scalar()
            return int(val or 0)


class SqlRepPRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `RepPRepositoryPort`."""

    def __init__(self, conn=None):
        super().__init__(conn=conn)

    def fechar(self) -> None:
        pass

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM empresas WHERE id = :empresa_id"),
                {"empresa_id": empresa_id},
            ).mappings().first()
            return dict(row) if row else {}

    def buscar_marcacao_por_idempotency_key(
        self, colaborador_id: int, idempotency_key: str
    ) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT m.*, c.nome AS colaborador_nome, c.cpf AS colaborador_cpf
                    FROM marcacoes m
                    JOIN colaboradores c ON m.colaborador_id = c.id
                    WHERE m.colaborador_id = :colaborador_id AND m.idempotency_key = :idempotency_key
                    ORDER BY m.id ASC
                    LIMIT 1
                """),
                {"colaborador_id": colaborador_id, "idempotency_key": idempotency_key},
            ).mappings().first()
            if row:
                return dict(row)

            ev_rows = conn.execute(
                text("""
                    SELECT payload FROM event_store
                    WHERE stream_id = 'rep_p-global' AND aggregate_id = :aggregate_id AND event_type = 'MarcacaoRegistrada'
                    ORDER BY version DESC LIMIT 20
                """),
                {"aggregate_id": str(colaborador_id)},
            ).mappings().all()
            for ev_row in ev_rows:
                raw_p = ev_row["payload"]
                payload = _json.loads(raw_p) if isinstance(raw_p, str) else (raw_p or {})
                reg = payload.get("registro") or {}
                if reg.get("idempotency_key") == idempotency_key:
                    return dict(reg)
            return None

    def verificar_dispositivo_conhecido(self, colaborador_id: int, device_id: str) -> bool:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT 1 FROM marcacoes
                    WHERE colaborador_id = :colaborador_id AND device_id = :device_id
                    LIMIT 1
                """),
                {"colaborador_id": colaborador_id, "device_id": device_id},
            ).first()
            return row is not None

    def buscar_ultima_marcacao_colaborador(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT nsr, data_hora_marcacao, data_hora_gravacao FROM marcacoes
                    WHERE colaborador_id = :colaborador_id ORDER BY nsr DESC LIMIT 1
                """),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            best = dict(row) if row else None

            ev_row = conn.execute(
                text("""
                    SELECT payload FROM event_store
                    WHERE stream_id = 'rep_p-global' AND aggregate_id = :aggregate_id AND event_type = 'MarcacaoRegistrada'
                    ORDER BY version DESC LIMIT 1
                """),
                {"aggregate_id": str(colaborador_id)},
            ).mappings().first()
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
            row = conn.execute(
                text("SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1")
            ).mappings().first()
            best = dict(row) if row else None

            ev_row = conn.execute(
                text("""
                    SELECT payload FROM event_store
                    WHERE stream_id = 'rep_p-global' AND event_type = 'MarcacaoRegistrada'
                    ORDER BY version DESC LIMIT 1
                """)
            ).mappings().first()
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
            expected_version = int(
                conn.execute(
                    text("SELECT COALESCE(MAX(version), 0) FROM event_store WHERE stream_id = 'rep_p-global'")
                ).scalar_one()
            )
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

            ev_id = conn.execute(
                text("SELECT id FROM event_store WHERE stream_id = 'rep_p-global' AND version = :version"),
                {"version": next_version},
            ).scalar()
            return int(ev_id or 0)

    def _aplicar_projecao_na_conexao(
        self, conn, registro: dict, justificativa_voluntaria: Optional[str] = None, event_id: Optional[int] = None
    ) -> None:
        exists_m = conn.execute(
            text("SELECT 1 FROM marcacoes WHERE nsr = :nsr LIMIT 1"),
            {"nsr": registro["nsr"]},
        ).first()
        if exists_m is None:
            conn.execute(
                text("""
                    INSERT INTO marcacoes (
                        nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
                        tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
                        distancia_sede_metros, foto_base64, reconhecimento_facial_score,
                        hash_sha256, hash_anterior, idempotency_key, alerta_auditoria,
                        marcador_monotonico, device_id
                    ) VALUES (
                        :nsr, :colaborador_id, :cpf, :data_hora_marcacao, :data_hora_gravacao,
                        :tipo_coletor, :indicador_conexao, :latitude, :longitude, :precisao_gps,
                        :distancia_sede_metros, :foto_base64, :reconhecimento_facial_score,
                        :hash_sha256, :hash_anterior, :idempotency_key, :alerta_auditoria,
                        :marcador_monotonico, :device_id
                    )
                """),
                {
                    "nsr": registro["nsr"],
                    "colaborador_id": registro["colaborador_id"],
                    "cpf": registro["cpf"],
                    "data_hora_marcacao": registro["data_hora_marcacao"],
                    "data_hora_gravacao": registro["data_hora_gravacao"],
                    "tipo_coletor": registro["tipo_coletor"],
                    "indicador_conexao": registro["indicador_conexao"],
                    "latitude": registro["latitude"],
                    "longitude": registro["longitude"],
                    "precisao_gps": registro["precisao_gps"],
                    "distancia_sede_metros": registro["distancia_sede_metros"],
                    "foto_base64": registro["foto_base64"],
                    "reconhecimento_facial_score": registro["reconhecimento_facial_score"],
                    "hash_sha256": registro["hash_sha256"],
                    "hash_anterior": registro["hash_anterior"],
                    "idempotency_key": registro["idempotency_key"],
                    "alerta_auditoria": registro["alerta_auditoria"],
                    "marcador_monotonico": registro["marcador_monotonico"],
                    "device_id": registro["device_id"],
                },
            )

        if justificativa_voluntaria and str(justificativa_voluntaria).strip():
            exists_a = conn.execute(
                text("SELECT 1 FROM ajustes WHERE marcacao_id = :nsr LIMIT 1"),
                {"nsr": registro["nsr"]},
            ).first()
            if exists_a is None:
                dt_marcacao = registro["data_hora_marcacao"]
                data_hoje = dt_marcacao[:10]
                hora_batida_str = dt_marcacao[11:16]
                conn.execute(
                    text("""
                        INSERT INTO ajustes (
                            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                            marcacao_id, justificativa, motivo_legal, status
                        ) VALUES (
                            :colaborador_id, :data_ajuste, :hora_ajuste, 'INCLUSAO_PONTO',
                            :marcacao_id, :justificativa, 'Observação voluntária do colaborador', 'PENDENTE'
                        )
                    """),
                    {
                        "colaborador_id": registro["colaborador_id"],
                        "data_ajuste": data_hoje,
                        "hora_ajuste": hora_batida_str,
                        "marcacao_id": registro["nsr"],
                        "justificativa": str(justificativa_voluntaria).strip(),
                    },
                )

        if event_id is not None and event_id > 0:
            now_iso = datetime.now(timezone.utc).isoformat()
            conn.execute(
                text("""
                    INSERT INTO projection_watermarks (projection_name, last_event_id, last_nsr, updated_at)
                    VALUES ('marcacoes', :last_event_id, :last_nsr, :updated_at)
                    ON CONFLICT (projection_name) DO UPDATE SET
                        last_event_id = CASE
                            WHEN EXCLUDED.last_event_id > projection_watermarks.last_event_id THEN EXCLUDED.last_event_id
                            ELSE projection_watermarks.last_event_id
                        END,
                        last_nsr = CASE
                            WHEN EXCLUDED.last_nsr > projection_watermarks.last_nsr THEN EXCLUDED.last_nsr
                            ELSE projection_watermarks.last_nsr
                        END,
                        updated_at = EXCLUDED.updated_at
                """),
                {"last_event_id": event_id, "last_nsr": registro["nsr"], "updated_at": now_iso},
            )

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
        from .unit_of_work import SqlUnitOfWork

        sincronizados = 0
        with self._session(write=False) as (conn, _):
            wm_row = conn.execute(
                text("SELECT last_event_id FROM projection_watermarks WHERE projection_name = 'marcacoes'")
            ).mappings().first()
            last_event_id = int(wm_row["last_event_id"]) if wm_row else 0

            pendentes = [
                dict(r)
                for r in conn.execute(
                    text("""
                        SELECT id, payload FROM event_store
                        WHERE stream_id = 'rep_p-global' AND event_type = 'MarcacaoRegistrada' AND id > :last_event_id
                        ORDER BY id ASC
                    """),
                    {"last_event_id": last_event_id},
                ).mappings().all()
            ]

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
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO marcacoes (
                        nsr, colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao,
                        tipo_coletor, indicador_conexao, latitude, longitude, precisao_gps,
                        distancia_sede_metros, foto_base64, reconhecimento_facial_score,
                        hash_sha256, hash_anterior, idempotency_key, alerta_auditoria,
                        marcador_monotonico, device_id
                    ) VALUES (
                        :nsr, :colaborador_id, :cpf, :data_hora_marcacao, :data_hora_gravacao,
                        :tipo_coletor, :indicador_conexao, :latitude, :longitude, :precisao_gps,
                        :distancia_sede_metros, :foto_base64, :reconhecimento_facial_score,
                        :hash_sha256, :hash_anterior, :idempotency_key, :alerta_auditoria,
                        :marcador_monotonico, :device_id
                    )
                """),
                {
                    "nsr": registro["nsr"],
                    "colaborador_id": registro["colaborador_id"],
                    "cpf": registro["cpf"],
                    "data_hora_marcacao": registro["data_hora_marcacao"],
                    "data_hora_gravacao": registro["data_hora_gravacao"],
                    "tipo_coletor": registro["tipo_coletor"],
                    "indicador_conexao": registro["indicador_conexao"],
                    "latitude": registro["latitude"],
                    "longitude": registro["longitude"],
                    "precisao_gps": registro["precisao_gps"],
                    "distancia_sede_metros": registro["distancia_sede_metros"],
                    "foto_base64": registro["foto_base64"],
                    "reconhecimento_facial_score": registro["reconhecimento_facial_score"],
                    "hash_sha256": registro["hash_sha256"],
                    "hash_anterior": registro["hash_anterior"],
                    "idempotency_key": registro["idempotency_key"],
                    "alerta_auditoria": registro["alerta_auditoria"],
                    "marcador_monotonico": registro["marcador_monotonico"],
                    "device_id": registro["device_id"],
                },
            )

            if justificativa_voluntaria and justificativa_voluntaria.strip():
                dt_marcacao = registro["data_hora_marcacao"]
                data_hoje = dt_marcacao[:10]
                hora_batida_str = dt_marcacao[11:16]
                conn.execute(
                    text("""
                        INSERT INTO ajustes (
                            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                            marcacao_id, justificativa, motivo_legal, status
                        ) VALUES (
                            :colaborador_id, :data_ajuste, :hora_ajuste, 'INCLUSAO_PONTO',
                            :marcacao_id, :justificativa, 'Observação voluntária do colaborador', 'PENDENTE'
                        )
                    """),
                    {
                        "colaborador_id": registro["colaborador_id"],
                        "data_ajuste": data_hoje,
                        "hora_ajuste": hora_batida_str,
                        "marcacao_id": registro["nsr"],
                        "justificativa": justificativa_voluntaria.strip(),
                    },
                )

    def listar_marcacoes(self, colaborador_id: Optional[int], limite: int) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if colaborador_id:
                rows = conn.execute(
                    text("""
                        SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                               m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                               m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                               m.alerta_auditoria, m.desconsiderada, (m.foto_base64 IS NOT NULL) AS tem_foto,
                               c.nome AS colaborador_nome, c.matricula, c.cpf
                        FROM marcacoes m
                        JOIN colaboradores c ON m.colaborador_id = c.id
                        WHERE m.colaborador_id = :colaborador_id
                        ORDER BY m.nsr DESC LIMIT :limite
                    """),
                    {"colaborador_id": colaborador_id, "limite": limite},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT m.id, m.nsr, m.colaborador_id, m.data_hora_marcacao, m.data_hora_gravacao,
                               m.tipo_coletor, m.indicador_conexao, m.latitude, m.longitude,
                               m.distancia_sede_metros, m.reconhecimento_facial_score, m.hash_sha256,
                               m.alerta_auditoria, m.desconsiderada, (m.foto_base64 IS NOT NULL) AS tem_foto,
                               c.nome AS colaborador_nome, c.matricula, c.cpf
                        FROM marcacoes m
                        JOIN colaboradores c ON m.colaborador_id = c.id
                        ORDER BY m.nsr DESC LIMIT :limite
                    """),
                    {"limite": limite},
                ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_marcacao_por_id(self, marcacao_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT m.*, c.nome AS colaborador_nome, c.matricula, c.cpf AS colaborador_cpf
                    FROM marcacoes m
                    JOIN colaboradores c ON m.colaborador_id = c.id
                    WHERE m.id = :marcacao_id
                """),
                {"marcacao_id": marcacao_id},
            ).mappings().first()
            return dict(row) if row else None

    def listar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT nsr, data_hora_marcacao, tipo_coletor
                    FROM marcacoes
                    WHERE colaborador_id = :colaborador_id AND data_hora_marcacao LIKE :data_like AND desconsiderada = 0
                    ORDER BY nsr ASC
                """),
                {"colaborador_id": colaborador_id, "data_like": f"{data_iso}%"},
            ).mappings().all()
            return [dict(r) for r in rows]

    def verificar_folga_compensatoria(self, colaborador_id: int, data_iso: str) -> bool:
        try:
            with self._session(write=False) as (conn, _):
                row = conn.execute(
                    text("""
                        SELECT 1 FROM escalas_planejadas
                        WHERE colaborador_id = :colaborador_id AND data = :data_iso AND tipo_dia = 'FOLGA_COMPENSATORIA'
                    """),
                    {"colaborador_id": colaborador_id, "data_iso": data_iso},
                ).first()
                return row is not None
        except Exception:
            return False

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
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO credenciais_offline (id, colaborador_id, device_id, emitida_em, expira_em, revogada)
                    VALUES (:id, :colaborador_id, :device_id, :emitida_em, :expira_em, :revogada)
                """),
                {
                    "id": credencial["id"],
                    "colaborador_id": credencial["colaborador_id"],
                    "device_id": credencial["device_id"],
                    "emitida_em": credencial["emitida_em"],
                    "expira_em": credencial["expira_em"],
                    "revogada": credencial.get("revogada", 0),
                },
            )

    def buscar_credencial_offline(self, credencial_id: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM credenciais_offline WHERE id = :credencial_id"),
                {"credencial_id": credencial_id},
            ).mappings().first()
            return dict(row) if row else None

    def revogar_credenciais_offline(self, colaborador_id: int, device_id: Optional[str] = None) -> int:
        with self._session(write=True) as (conn, _):
            if device_id:
                res = conn.execute(
                    text("""
                        UPDATE credenciais_offline SET revogada = 1
                        WHERE colaborador_id = :colaborador_id AND device_id = :device_id AND revogada = 0
                    """),
                    {"colaborador_id": colaborador_id, "device_id": device_id},
                )
            else:
                res = conn.execute(
                    text("""
                        UPDATE credenciais_offline SET revogada = 1
                        WHERE colaborador_id = :colaborador_id AND revogada = 0
                    """),
                    {"colaborador_id": colaborador_id},
                )
            return int(res.rowcount or 0)


class SqlCltRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `CltRepositoryPort`."""

    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def listar_marcacoes_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if data_inicio and data_fim:
                dt_fim_obj = datetime.strptime(data_fim, "%Y-%m-%d").date() + timedelta(days=1)
                dt_fim_limite = f"{dt_fim_obj.strftime('%Y-%m-%d')} 12:00:00"
                rows = conn.execute(
                    text("""
                        SELECT * FROM marcacoes
                        WHERE colaborador_id = :colaborador_id AND data_hora_marcacao >= :dt_ini AND data_hora_marcacao <= :dt_fim
                        ORDER BY data_hora_marcacao ASC
                    """),
                    {
                        "colaborador_id": colaborador_id,
                        "dt_ini": f"{data_inicio} 00:00:00",
                        "dt_fim": dt_fim_limite,
                    },
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT * FROM marcacoes
                        WHERE colaborador_id = :colaborador_id AND data_hora_marcacao LIKE :mes_like
                        ORDER BY data_hora_marcacao ASC
                    """),
                    {"colaborador_id": colaborador_id, "mes_like": f"{mes_ano}%"},
                ).mappings().all()
            return [dict(r) for r in rows]

    def listar_ajustes_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if data_inicio and data_fim:
                inicio_periodo = data_inicio
                fim_periodo = data_fim
                rows = [
                    dict(r)
                    for r in conn.execute(
                        text("""
                            SELECT * FROM ajustes
                            WHERE colaborador_id = :colaborador_id AND data_ajuste >= :ini AND data_ajuste <= :fim
                        """),
                        {"colaborador_id": colaborador_id, "ini": inicio_periodo, "fim": fim_periodo},
                    ).mappings().all()
                ]
            else:
                ano, mes = [int(x) for x in (mes_ano or "").split("-")]
                ultimo_dia = calendar.monthrange(ano, mes)[1]
                inicio_periodo = f"{mes_ano}-01"
                fim_periodo = f"{mes_ano}-{ultimo_dia:02d}"
                rows = [
                    dict(r)
                    for r in conn.execute(
                        text("""
                            SELECT * FROM ajustes
                            WHERE colaborador_id = :colaborador_id AND data_ajuste LIKE :mes_like
                        """),
                        {"colaborador_id": colaborador_id, "mes_like": f"{mes_ano}%"},
                    ).mappings().all()
                ]

            try:
                at_rows = conn.execute(
                    text("""
                        SELECT a.*, d.data_inicio, d.data_fim, d.horas_abono
                        FROM ajustes a
                        JOIN detalhes_atestado d ON d.ajuste_id = a.id
                        WHERE a.colaborador_id = :colaborador_id AND d.data_inicio <= :fim AND d.data_fim >= :ini
                    """),
                    {"colaborador_id": colaborador_id, "fim": fim_periodo, "ini": inicio_periodo},
                ).mappings().all()
                existentes = {(r.get("id"), r.get("data_ajuste")) for r in rows}
                dt_inicio_mes = datetime.strptime(inicio_periodo, "%Y-%m-%d").date()
                dt_fim_mes = datetime.strptime(fim_periodo, "%Y-%m-%d").date()
                for at in at_rows:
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

    def buscar_espelho_mensal(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            rows = [
                dict(r)
                for r in conn.execute(
                    text("""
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
                        WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano
                        ORDER BY versao DESC
                    """),
                    {"colaborador_id": colaborador_id, "mes_ano": mes_ano},
                ).mappings().all()
            ]
            if not rows:
                return None
            latest = dict(rows[0])
            latest["versoes"] = rows
            return latest

    def listar_datas_afastamento_periodo(
        self,
        colaborador_id: int,
        mes_ano: Optional[str] = None,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> dict:
        with self._session(write=False) as (conn, _):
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

            queries = [
                (
                    "FERIAS",
                    """
                    SELECT data_inicio, data_fim
                    FROM solicitacoes_ferias
                    WHERE colaborador_id = :colaborador_id AND status = 'APROVADA' AND data_inicio <= :fim AND data_fim >= :ini
                    """,
                ),
                (
                    "ATESTADO",
                    """
                    SELECT d.data_inicio, d.data_fim
                    FROM detalhes_atestado d
                    JOIN ajustes a ON d.ajuste_id = a.id
                    WHERE a.colaborador_id = :colaborador_id AND a.status = 'APROVADO' AND d.data_inicio <= :fim AND d.data_fim >= :ini
                    """,
                ),
            ]
            for tipo, sql in queries:
                rows = conn.execute(
                    text(sql),
                    {"colaborador_id": colaborador_id, "fim": fim_periodo, "ini": inicio_periodo},
                ).mappings().all()
                for row in rows:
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


class SqlPtrpRepository(SqlRepositoryBase):
    """Implementação SQL concreta de `PtrpRepositoryPort`."""

    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM competencias WHERE mes_ano = :mes_ano"),
                {"mes_ano": mes_ano},
            ).mappings().first()
            return dict(row) if row else None

    def inserir_ajuste(
        self, dados_ajuste: dict, desconsiderar_marcacao_id: Optional[int] = None
    ) -> int:
        with self._session(write=True) as (conn, _):
            ajuste_id = int(
                conn.execute(
                    text("""
                        INSERT INTO ajustes (
                            colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                            marcacao_id, justificativa, motivo_legal, anexo_nome,
                            status, aprovado_por, aprovador_usuario_id, data_aprovacao
                        ) VALUES (
                            :colaborador_id, :data_ajuste, :hora_ajuste, :tipo_ajuste,
                            :marcacao_id, :justificativa, :motivo_legal, :anexo_nome,
                            :status, :aprovado_por, :aprovador_usuario_id, :data_aprovacao
                        )
                        RETURNING id
                    """),
                    {
                        "colaborador_id": dados_ajuste["colaborador_id"],
                        "data_ajuste": dados_ajuste["data_ajuste"],
                        "hora_ajuste": dados_ajuste["hora_ajuste"],
                        "tipo_ajuste": dados_ajuste["tipo_ajuste"],
                        "marcacao_id": dados_ajuste["marcacao_id"],
                        "justificativa": dados_ajuste["justificativa"],
                        "motivo_legal": dados_ajuste["motivo_legal"],
                        "anexo_nome": dados_ajuste["anexo_nome"],
                        "status": dados_ajuste["status"],
                        "aprovado_por": dados_ajuste["aprovado_por"],
                        "aprovador_usuario_id": dados_ajuste["aprovador_usuario_id"],
                        "data_aprovacao": dados_ajuste["data_aprovacao"],
                    },
                ).scalar_one()
            )

            if desconsiderar_marcacao_id:
                conn.execute(
                    text("""
                        UPDATE marcacoes
                        SET desconsiderada = 1, motivo_desconsideracao = :justificativa
                        WHERE id = :marcacao_id
                    """),
                    {"justificativa": dados_ajuste["justificativa"], "marcacao_id": desconsiderar_marcacao_id},
                )

            return ajuste_id

    def listar_ajustes(self, colaborador_id: Optional[int] = None) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if colaborador_id:
                rows = conn.execute(
                    text("""
                        SELECT a.*, c.nome AS colaborador_nome, c.matricula
                        FROM ajustes a
                        JOIN colaboradores c ON a.colaborador_id = c.id
                        WHERE a.colaborador_id = :colaborador_id
                        ORDER BY a.id DESC
                    """),
                    {"colaborador_id": colaborador_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT a.*, c.nome AS colaborador_nome, c.matricula
                        FROM ajustes a
                        JOIN colaboradores c ON a.colaborador_id = c.id
                        ORDER BY a.id DESC
                    """)
                ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_ajuste_por_id(self, ajuste_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT a.*, c.nome AS colaborador_nome, c.matricula
                    FROM ajustes a
                    JOIN colaboradores c ON a.colaborador_id = c.id
                    WHERE a.id = :ajuste_id
                """),
                {"ajuste_id": ajuste_id},
            ).mappings().first()
            return dict(row) if row else None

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

            if desconsiderar_marcacao_id:
                conn.execute(
                    text("""
                        UPDATE marcacoes
                        SET desconsiderada = 1, motivo_desconsideracao = :motivo
                        WHERE id = :marcacao_id
                    """),
                    {
                        "motivo": motivo_desconsideracao or justificativa_decisao,
                        "marcacao_id": desconsiderar_marcacao_id,
                    },
                )

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            return listar_liderados_gestor_sql(conn, role, colaborador_id)

    def listar_ajustes_pendentes_equipe(self, liderados_ids: List[int]) -> List[dict]:
        if not liderados_ids:
            return []
        stmt = text("""
            SELECT a.id, a.colaborador_id, a.data_ajuste, a.hora_ajuste, a.tipo_ajuste,
                   a.justificativa, a.status, c.nome AS colaborador_nome, c.cargo
            FROM ajustes a
            JOIN colaboradores c ON a.colaborador_id = c.id
            WHERE a.status = 'PENDENTE' AND a.colaborador_id IN :liderados_ids
            ORDER BY a.id DESC
        """).bindparams(bindparam("liderados_ids", expanding=True))
        with self._session(write=False) as (conn, _):
            rows = conn.execute(stmt, {"liderados_ids": list(liderados_ids)}).mappings().all()
            return [dict(r) for r in rows]

    def contar_marcacoes_dia(self, colaborador_id: int, data_iso: str) -> int:
        with self._session(write=False) as (conn, _):
            return int(
                conn.execute(
                    text("""
                        SELECT COUNT(*) FROM marcacoes
                        WHERE colaborador_id = :colaborador_id AND data_hora_marcacao LIKE :data_like
                    """),
                    {"colaborador_id": colaborador_id, "data_like": f"{data_iso}%"},
                ).scalar_one()
            )

    def listar_todos_colaboradores(self) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(text("SELECT * FROM colaboradores ORDER BY id ASC")).mappings().all()
            return [dict(r) for r in rows]

    def salvar_fechamento_competencia(
        self,
        mes_ano: str,
        versao_atual: int,
        fechado_em: str,
        fechado_por: str,
        espelhos_calculados: List[dict]
    ) -> None:
        with self._session(write=True) as (conn, _):
            comp = conn.execute(
                text("SELECT id FROM competencias WHERE mes_ano = :mes_ano"),
                {"mes_ano": mes_ano},
            ).first()
            if comp:
                conn.execute(
                    text("""
                        UPDATE competencias
                        SET status = 'FECHADO', fechado_em = :fechado_em, fechado_por = :fechado_por
                        WHERE mes_ano = :mes_ano
                    """),
                    {"fechado_em": fechado_em, "fechado_por": fechado_por, "mes_ano": mes_ano},
                )
            else:
                conn.execute(
                    text("""
                        INSERT INTO competencias (mes_ano, status, versao_atual, fechado_em, fechado_por)
                        VALUES (:mes_ano, 'FECHADO', :versao_atual, :fechado_em, :fechado_por)
                    """),
                    {
                        "mes_ano": mes_ano,
                        "versao_atual": versao_atual,
                        "fechado_em": fechado_em,
                        "fechado_por": fechado_por,
                    },
                )

            for esp in espelhos_calculados:
                cid = esp["colaborador_id"]
                tot = esp["totais"]
                esp_row = conn.execute(
                    text("""
                        SELECT id FROM espelho_mensal
                        WHERE colaborador_id = :cid AND mes_ano = :mes_ano AND versao = :versao
                    """),
                    {"cid": cid, "mes_ano": mes_ano, "versao": versao_atual},
                ).mappings().first()

                if esp_row:
                    conn.execute(
                        text("""
                            UPDATE espelho_mensal
                            SET total_horas_trabalhadas = :trab,
                                total_horas_extras_50 = :he50,
                                total_horas_extras_100 = :he100,
                                total_adicional_noturno = :noturno,
                                saldo_mes_minutos = :saldo,
                                status = 'FECHADO'
                            WHERE id = :esp_id
                        """),
                        {
                            "trab": tot["trabalhado_formatado"],
                            "he50": tot["he_50_formatado"],
                            "he100": tot["he_100_formatado"],
                            "noturno": tot["noturno_formatado"],
                            "saldo": tot["saldo_banco_minutos"],
                            "esp_id": esp_row["id"],
                        },
                    )
                else:
                    conn.execute(
                        text("""
                            INSERT INTO espelho_mensal (
                                colaborador_id, mes_ano, versao,
                                total_horas_trabalhadas, total_horas_extras_50,
                                total_horas_extras_100, total_adicional_noturno,
                                saldo_mes_minutos, assinado_colaborador, status
                            ) VALUES (
                                :cid, :mes_ano, :versao,
                                :trab, :he50, :he100, :noturno,
                                :saldo, 0, 'FECHADO'
                            )
                        """),
                        {
                            "cid": cid,
                            "mes_ano": mes_ano,
                            "versao": versao_atual,
                            "trab": tot["trabalhado_formatado"],
                            "he50": tot["he_50_formatado"],
                            "he100": tot["he_100_formatado"],
                            "noturno": tot["noturno_formatado"],
                            "saldo": tot["saldo_banco_minutos"],
                        },
                    )

    def salvar_reabertura_competencia(
        self,
        mes_ano: str,
        nova_versao: int,
        reaberto_em: str,
        reaberto_por: str,
        motivo: str
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE competencias
                    SET status = 'ABERTO',
                        versao_atual = :nova_versao,
                        reaberto_em = :reaberto_em,
                        reaberto_por = :reaberto_por,
                        motivo_reabertura = :motivo
                    WHERE mes_ano = :mes_ano
                """),
                {
                    "nova_versao": nova_versao,
                    "reaberto_em": reaberto_em,
                    "reaberto_por": reaberto_por,
                    "motivo": motivo,
                    "mes_ano": mes_ano,
                },
            )

            colaboradores_ids = [
                r["id"]
                for r in conn.execute(text("SELECT id FROM colaboradores ORDER BY id ASC")).mappings().all()
            ]

            for cid in colaboradores_ids:
                exists = conn.execute(
                    text("""
                        SELECT id FROM espelho_mensal
                        WHERE colaborador_id = :cid AND mes_ano = :mes_ano AND versao = :versao
                    """),
                    {"cid": cid, "mes_ano": mes_ano, "versao": nova_versao},
                ).first()
                if not exists:
                    conn.execute(
                        text("""
                            INSERT INTO espelho_mensal (
                                colaborador_id, mes_ano, versao, assinado_colaborador, status
                            ) VALUES (:cid, :mes_ano, :versao, 0, 'ABERTO')
                        """),
                        {"cid": cid, "mes_ano": mes_ano, "versao": nova_versao},
                    )

    def listar_historico_espelhos_competencia(self, mes_ano: str) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT e.*, c.nome AS colaborador_nome
                    FROM espelho_mensal e
                    JOIN colaboradores c ON e.colaborador_id = c.id
                    WHERE e.mes_ano = :mes_ano
                    ORDER BY e.colaborador_id ASC, e.versao ASC
                """),
                {"mes_ano": mes_ano},
            ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_ultimo_espelho_colaborador(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT status, versao, COALESCE(status_assinatura, 'AGUARDANDO_COLABORADOR') AS status_assinatura
                    FROM espelho_mensal
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano
                    ORDER BY versao DESC LIMIT 1
                """),
                {"colaborador_id": colaborador_id, "mes_ano": mes_ano},
            ).mappings().first()
            return dict(row) if row else None

    def salvar_assinatura_espelho(
        self,
        colaborador_id: int,
        mes_ano: str,
        versao: int,
        data_assinatura: str,
        ip_assinatura: str,
        hash_espelho: str
    ) -> None:
        with self._session(write=True) as (conn, _):
            existente = conn.execute(
                text("""
                    SELECT id FROM espelho_mensal
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano AND versao = :versao
                """),
                {"colaborador_id": colaborador_id, "mes_ano": mes_ano, "versao": versao},
            ).mappings().first()

            if existente:
                conn.execute(
                    text("""
                        UPDATE espelho_mensal
                        SET assinado_colaborador = 1,
                            data_assinatura = :data_assinatura,
                            ip_assinatura = :ip_assinatura,
                            hash_integridade_espelho = :hash_espelho,
                            status_assinatura = CASE WHEN COALESCE(assinado_gestor, 0) = 1 THEN 'HOMOLOGADO' ELSE 'AGUARDANDO_GESTOR' END,
                            motivo_contestacao = NULL,
                            status = 'FECHADO'
                        WHERE id = :esp_id
                    """),
                    {
                        "data_assinatura": data_assinatura,
                        "ip_assinatura": ip_assinatura,
                        "hash_espelho": hash_espelho,
                        "esp_id": existente["id"],
                    },
                )
            else:
                conn.execute(
                    text("""
                        INSERT INTO espelho_mensal (
                            colaborador_id, mes_ano, versao,
                            assinado_colaborador, data_assinatura, ip_assinatura,
                            hash_integridade_espelho, status_assinatura, status
                        ) VALUES (
                            :colaborador_id, :mes_ano, :versao,
                            1, :data_assinatura, :ip_assinatura,
                            :hash_espelho, 'AGUARDANDO_GESTOR', 'FECHADO'
                        )
                    """),
                    {
                        "colaborador_id": colaborador_id,
                        "mes_ano": mes_ano,
                        "versao": versao,
                        "data_assinatura": data_assinatura,
                        "ip_assinatura": ip_assinatura,
                        "hash_espelho": hash_espelho,
                    },
                )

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
        super().__init__(conn=conn)
        self._in_tx = False

    def listar_todas_marcacoes_ordenadas(self) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT nsr, cpf, data_hora_marcacao, data_hora_gravacao,
                           tipo_coletor, indicador_conexao, hash_sha256, hash_anterior
                    FROM marcacoes
                    ORDER BY nsr ASC
                """)
            ).mappings().all()
            return [dict(r) for r in rows]

    def obter_empresa_padrao(self) -> dict:
        with self._session(write=False) as (conn, _):
            row = conn.execute(text("SELECT * FROM empresas ORDER BY id ASC LIMIT 1")).mappings().first()
            return dict(row) if row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}

    def buscar_empresa_por_id(self, empresa_id: int) -> dict:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM empresas WHERE id = :empresa_id"),
                {"empresa_id": empresa_id},
            ).mappings().first()
            if not row:
                row = conn.execute(text("SELECT * FROM empresas ORDER BY id ASC LIMIT 1")).mappings().first()
            return dict(row) if row else {"id": empresa_id, "razao_social": "EMPRESA PADRÃO", "cnpj": "00.000.000/0001-00"}

    def listar_marcacoes_intervalo(
        self,
        data_inicio: Optional[str],
        data_fim: Optional[str],
        colaborador_id: Optional[int] = None
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            clauses = ["1=1"]
            params: dict[str, Any] = {}
            if colaborador_id is not None:
                clauses.append("colaborador_id = :colaborador_id")
                params["colaborador_id"] = colaborador_id
            if data_inicio:
                clauses.append("substr(data_hora_marcacao, 1, 10) >= :data_inicio")
                params["data_inicio"] = data_inicio
            if data_fim:
                clauses.append("substr(data_hora_marcacao, 1, 10) <= :data_fim")
                params["data_fim"] = data_fim
            rows = conn.execute(
                text(f"SELECT * FROM marcacoes WHERE {' AND '.join(clauses)} ORDER BY nsr ASC"),
                params,
            ).mappings().all()
            return [dict(r) for r in rows]

    def listar_colaboradores_fiscal(
        self,
        role: str,
        usuario_colaborador_id: Optional[int],
        filtro_colaborador_id: Optional[int] = None,
        empresa_id: Optional[int] = None
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if filtro_colaborador_id is not None:
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE id = :cid"),
                    {"cid": filtro_colaborador_id},
                ).mappings().all()
            elif empresa_id is not None:
                if role == "admin":
                    rows = conn.execute(
                        text("SELECT * FROM colaboradores WHERE empresa_id = :empresa_id ORDER BY nome ASC"),
                        {"empresa_id": empresa_id},
                    ).mappings().all()
                else:
                    rows = conn.execute(
                        text("SELECT * FROM colaboradores WHERE empresa_id = :empresa_id AND (gestor_id = :ucid OR id = :ucid) ORDER BY nome ASC"),
                        {"empresa_id": empresa_id, "ucid": usuario_colaborador_id},
                    ).mappings().all()
            else:
                if role == "admin":
                    rows = conn.execute(text("SELECT * FROM colaboradores ORDER BY id ASC")).mappings().all()
                else:
                    rows = conn.execute(
                        text("SELECT * FROM colaboradores WHERE gestor_id = :ucid OR id = :ucid ORDER BY id ASC"),
                        {"ucid": usuario_colaborador_id},
                    ).mappings().all()
            return [dict(r) for r in rows]

    def listar_ajustes_intervalo(
        self,
        colaborador_id: int,
        data_inicio: str,
        data_fim: str,
        apenas_inclusao: Optional[bool] = None
    ) -> List[dict]:
        params = {"colaborador_id": colaborador_id, "data_inicio": data_inicio, "data_fim": data_fim}
        with self._session(write=False) as (conn, _):
            if apenas_inclusao is True:
                rows = conn.execute(
                    text("""
                        SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, aprovado_por, status, data_aprovacao
                        FROM ajustes
                        WHERE colaborador_id = :colaborador_id AND data_ajuste >= :data_inicio AND data_ajuste <= :data_fim AND tipo_ajuste = 'INCLUSAO_PONTO'
                        ORDER BY data_ajuste ASC, hora_ajuste ASC
                    """),
                    params,
                ).mappings().all()
            elif apenas_inclusao is False:
                rows = conn.execute(
                    text("""
                        SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, motivo_legal, anexo_nome, aprovado_por, status, data_aprovacao
                        FROM ajustes
                        WHERE colaborador_id = :colaborador_id AND data_ajuste >= :data_inicio AND data_ajuste <= :data_fim AND tipo_ajuste != 'INCLUSAO_PONTO'
                        ORDER BY data_ajuste ASC
                    """),
                    params,
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT * FROM ajustes
                        WHERE colaborador_id = :colaborador_id AND data_ajuste >= :data_inicio AND data_ajuste <= :data_fim
                        ORDER BY data_ajuste ASC
                    """),
                    params,
                ).mappings().all()
            return [dict(r) for r in rows]

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return SqlPtrpRepository(conn=conn).obter_competencia(mes_ano)

    def listar_rubricas_empresa(self, empresa_id: int) -> dict:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("SELECT * FROM rubricas_folha WHERE empresa_id = :empresa_id"),
                {"empresa_id": empresa_id},
            ).mappings().all()
            return {r["tipo_evento"]: dict(r) for r in rows}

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
        super().__init__(conn=conn)

    def obter_turnos(self, empresa_id: Optional[int] = None) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if empresa_id is not None:
                rows = conn.execute(
                    text("SELECT * FROM turnos_trabalho WHERE empresa_id = :empresa_id AND ativo = 1 ORDER BY horario_inicio"),
                    {"empresa_id": empresa_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("SELECT * FROM turnos_trabalho WHERE ativo = 1 ORDER BY horario_inicio")
                ).mappings().all()
            return [dict(r) for r in rows]

    def obter_turno_por_id(self, turno_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM turnos_trabalho WHERE id = :turno_id"),
                {"turno_id": turno_id},
            ).mappings().first()
            return dict(row) if row else None

    def salvar_turno(self, turno_data: dict) -> int:
        with self._session(write=True) as (conn, _):
            if turno_data.get("id"):
                conn.execute(
                    text("""
                        UPDATE turnos_trabalho SET
                            nome = :nome, horario_inicio = :horario_inicio, horario_fim = :horario_fim,
                            duracao_minutos = :duracao_minutos, intervalo_minutos = :intervalo_minutos,
                            quorum_minimo = :quorum_minimo, cor_identificadora = :cor_identificadora, ativo = :ativo
                        WHERE id = :turno_id
                    """),
                    {
                        "nome": turno_data["nome"],
                        "horario_inicio": turno_data["horario_inicio"],
                        "horario_fim": turno_data["horario_fim"],
                        "duracao_minutos": turno_data.get("duracao_minutos", 480),
                        "intervalo_minutos": turno_data.get("intervalo_minutos", 60),
                        "quorum_minimo": turno_data.get("quorum_minimo", 4),
                        "cor_identificadora": turno_data.get("cor_identificadora", "#17352A"),
                        "ativo": turno_data.get("ativo", 1),
                        "turno_id": turno_data["id"],
                    },
                )
                return int(turno_data["id"])
            return int(
                conn.execute(
                    text("""
                        INSERT INTO turnos_trabalho (
                            empresa_id, nome, horario_inicio, horario_fim, duracao_minutos,
                            intervalo_minutos, quorum_minimo, cor_identificadora, ativo
                        ) VALUES (
                            :empresa_id, :nome, :horario_inicio, :horario_fim, :duracao_minutos,
                            :intervalo_minutos, :quorum_minimo, :cor_identificadora, :ativo
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": turno_data["empresa_id"],
                        "nome": turno_data["nome"],
                        "horario_inicio": turno_data["horario_inicio"],
                        "horario_fim": turno_data["horario_fim"],
                        "duracao_minutos": turno_data.get("duracao_minutos", 480),
                        "intervalo_minutos": turno_data.get("intervalo_minutos", 60),
                        "quorum_minimo": turno_data.get("quorum_minimo", 4),
                        "cor_identificadora": turno_data.get("cor_identificadora", "#17352A"),
                        "ativo": turno_data.get("ativo", 1),
                    },
                ).scalar_one()
            )

    def obter_grade_mes(
        self, mes_ano: str, empresa_id: Optional[int] = None, turno_id: Optional[int] = None
    ) -> List[dict]:
        clauses = ["e.data LIKE :prefixo"]
        params: dict[str, Any] = {"prefixo": f"{mes_ano}%"}
        if empresa_id is not None:
            clauses.append("c.empresa_id = :empresa_id")
            params["empresa_id"] = empresa_id
        if turno_id is not None:
            clauses.append("e.turno_id = :turno_id")
            params["turno_id"] = turno_id

        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text(f"""
                    SELECT e.*, c.nome AS colaborador_nome, c.matricula, c.departamento,
                           t.nome AS turno_nome, t.horario_inicio, t.horario_fim,
                           t.quorum_minimo, t.cor_identificadora
                    FROM escalas_planejadas e
                    JOIN colaboradores c ON c.id = e.colaborador_id
                    JOIN turnos_trabalho t ON t.id = e.turno_id
                    WHERE {' AND '.join(clauses)}
                    ORDER BY e.data, t.horario_inicio
                """),
                params,
            ).mappings().all()
            return [dict(r) for r in rows]

    def obter_escalas_colaborador(
        self, colaborador_id: int, data_inicio: str, data_fim: str
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT e.*, t.nome AS turno_nome, t.horario_inicio, t.horario_fim, t.quorum_minimo
                    FROM escalas_planejadas e
                    JOIN turnos_trabalho t ON t.id = e.turno_id
                    WHERE e.colaborador_id = :colaborador_id AND e.data >= :data_inicio AND e.data <= :data_fim
                    ORDER BY e.data
                """),
                {"colaborador_id": colaborador_id, "data_inicio": data_inicio, "data_fim": data_fim},
            ).mappings().all()
            return [dict(r) for r in rows]

    def obter_solicitacoes(
        self, empresa_id: int, status: Optional[str] = None, colaborador_id: Optional[int] = None
    ) -> List[dict]:
        clauses = ["c.empresa_id = :empresa_id"]
        params: dict[str, Any] = {"empresa_id": empresa_id}
        if status:
            clauses.append("s.status = :status")
            params["status"] = status
        if colaborador_id:
            clauses.append("s.colaborador_id = :colaborador_id")
            params["colaborador_id"] = colaborador_id

        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text(f"""
                    SELECT s.*, c.nome AS colaborador_nome, c.matricula, c.departamento,
                           t.nome AS turno_nome, t.horario_inicio, t.horario_fim,
                           sub.nome AS substituto_nome
                    FROM solicitacoes_escala s
                    JOIN colaboradores c ON c.id = s.colaborador_id
                    JOIN turnos_trabalho t ON t.id = s.turno_solicitado_id
                    LEFT JOIN colaboradores sub ON sub.id = s.substituto_id
                    WHERE {' AND '.join(clauses)}
                    ORDER BY s.data_solicitada DESC, s.id DESC
                """),
                params,
            ).mappings().all()
            return [dict(r) for r in rows]

    def obter_solicitacao_por_id(self, solicitacao_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT s.*, c.nome AS colaborador_nome, c.empresa_id,
                           t.nome AS turno_nome, t.horario_inicio, t.horario_fim
                    FROM solicitacoes_escala s
                    JOIN colaboradores c ON c.id = s.colaborador_id
                    JOIN turnos_trabalho t ON t.id = s.turno_solicitado_id
                    WHERE s.id = :solicitacao_id
                """),
                {"solicitacao_id": solicitacao_id},
            ).mappings().first()
            return dict(row) if row else None

    def projetar_evento_escala(self, event_type: Any, payload: Optional[dict] = None, version: int = 1) -> None:
        if hasattr(event_type, "event_type") and hasattr(event_type, "payload"):
            actual_payload = event_type.payload
            actual_version = getattr(event_type, "version", 1)
            actual_type = event_type.event_type
        else:
            actual_type = str(event_type)
            actual_payload = payload or {}
            actual_version = version

        with self._session(write=True) as (conn, _):
            now_iso = datetime.now().isoformat()
            if actual_type == "SolicitacaoEscalaSubmetida":
                solic_id_raw = actual_payload.get("solicitacao_id")
                solic_id = int(solic_id_raw) if str(solic_id_raw).isdigit() else None
                base_params = {
                    "colaborador_id": actual_payload["colaborador_id"],
                    "tipo_solicitacao": actual_payload["tipo_solicitacao"],
                    "data_solicitada": actual_payload["data_solicitada"],
                    "turno_solicitado_id": actual_payload["turno_solicitado_id"],
                    "motivo": actual_payload["motivo"],
                    "status": actual_payload.get("status", "PENDENTE"),
                    "stream_version": actual_version,
                    "criado_em": now_iso,
                }
                if solic_id:
                    conn.execute(
                        text("""
                            INSERT INTO solicitacoes_escala (
                                id, colaborador_id, tipo_solicitacao, data_solicitada, turno_solicitado_id,
                                motivo, status, stream_version, criado_em
                            ) VALUES (
                                :id, :colaborador_id, :tipo_solicitacao, :data_solicitada, :turno_solicitado_id,
                                :motivo, :status, :stream_version, :criado_em
                            )
                        """),
                        {"id": solic_id, **base_params},
                    )
                else:
                    conn.execute(
                        text("""
                            INSERT INTO solicitacoes_escala (
                                colaborador_id, tipo_solicitacao, data_solicitada, turno_solicitado_id,
                                motivo, status, stream_version, criado_em
                            ) VALUES (
                                :colaborador_id, :tipo_solicitacao, :data_solicitada, :turno_solicitado_id,
                                :motivo, :status, :stream_version, :criado_em
                            )
                        """),
                        base_params,
                    )

            elif actual_type == "SolicitacaoEscalaHomologada":
                solic_id = int(actual_payload["solicitacao_id"])
                conn.execute(
                    text("""
                        UPDATE solicitacoes_escala SET
                            status = 'APROVADO',
                            substituto_id = :substituto_id,
                            data_folga_compensatoria = :data_folga_compensatoria,
                            aprovado_por_usuario_id = :aprovado_por_usuario_id,
                            aprovado_em = :aprovado_em,
                            justificativa_decisao = :justificativa_decisao,
                            stream_version = :stream_version
                        WHERE id = :solic_id
                    """),
                    {
                        "substituto_id": actual_payload.get("substituto_id"),
                        "data_folga_compensatoria": actual_payload.get("data_folga_compensatoria"),
                        "aprovado_por_usuario_id": actual_payload.get("aprovado_por_usuario_id"),
                        "aprovado_em": actual_payload.get("aprovado_em", now_iso),
                        "justificativa_decisao": actual_payload.get("justificativa_decisao"),
                        "stream_version": actual_version,
                        "solic_id": solic_id,
                    },
                )

            elif actual_type == "SolicitacaoEscalaRecusada":
                solic_id = int(actual_payload["solicitacao_id"])
                conn.execute(
                    text("""
                        UPDATE solicitacoes_escala SET
                            status = 'RECUSADO',
                            aprovado_por_usuario_id = :aprovado_por_usuario_id,
                            aprovado_em = :aprovado_em,
                            justificativa_decisao = :justificativa_decisao,
                            stream_version = :stream_version
                        WHERE id = :solic_id
                    """),
                    {
                        "aprovado_por_usuario_id": actual_payload.get("aprovado_por_usuario_id"),
                        "aprovado_em": actual_payload.get("aprovado_em", now_iso),
                        "justificativa_decisao": actual_payload.get("justificativa_decisao"),
                        "stream_version": actual_version,
                        "solic_id": solic_id,
                    },
                )

            elif actual_type in ("EscalaDiariaAtribuida", "FolgaCompensatoriaAgendada", "PlantaoEmergencialAlocado"):
                conn.execute(
                    text("""
                        INSERT INTO escalas_planejadas (
                            colaborador_id, turno_id, data, inicio_previsto, fim_previsto,
                            tipo_dia, origem_escala, solicitacao_origem_id, stream_version,
                            publicada, atualizado_em
                        ) VALUES (
                            :colaborador_id, :turno_id, :data, :inicio_previsto, :fim_previsto,
                            :tipo_dia, :origem_escala, :solicitacao_origem_id, :stream_version,
                            1, :atualizado_em
                        )
                        ON CONFLICT (colaborador_id, data) DO UPDATE SET
                            turno_id = EXCLUDED.turno_id,
                            inicio_previsto = EXCLUDED.inicio_previsto,
                            fim_previsto = EXCLUDED.fim_previsto,
                            tipo_dia = EXCLUDED.tipo_dia,
                            origem_escala = EXCLUDED.origem_escala,
                            solicitacao_origem_id = EXCLUDED.solicitacao_origem_id,
                            stream_version = EXCLUDED.stream_version,
                            atualizado_em = EXCLUDED.atualizado_em
                    """),
                    {
                        "colaborador_id": actual_payload["colaborador_id"],
                        "turno_id": actual_payload["turno_id"],
                        "data": actual_payload["data"],
                        "inicio_previsto": actual_payload["inicio_previsto"],
                        "fim_previsto": actual_payload["fim_previsto"],
                        "tipo_dia": actual_payload["tipo_dia"],
                        "origem_escala": actual_payload.get("origem_escala", "GRADE_REGULAR"),
                        "solicitacao_origem_id": actual_payload.get("solicitacao_origem_id"),
                        "stream_version": actual_version,
                        "atualizado_em": now_iso,
                    },
                )
