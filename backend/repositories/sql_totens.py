"""
backend/repositories/sql_totens.py: Repositório SQL concreto para Gestão de Totens (ADR-007).
"""
from datetime import datetime
from typing import List, Optional

from ..database import get_connection
from .shared_queries import registrar_auditoria_lgpd_sql


class SqlTotensRepository:
    def __init__(self, conn=None):
        self._conn = conn

    def _acquire_conn(self):
        if self._conn is not None:
            return self._conn, False
        return get_connection(), True

    def criar_totem(self, dados: dict) -> dict:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            now_iso = datetime.now().isoformat()
            c.execute(
                """
                INSERT INTO totens (
                    empresa_id, identificador_dispositivo, token_hash, nome,
                    local_instalacao, ativo, ultimo_ping_at, ip_origem,
                    bateria_nivel, versao_app, criado_em, criado_por_usuario_id
                ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados["empresa_id"],
                    dados["identificador_dispositivo"],
                    dados["token_hash"],
                    dados["nome"],
                    dados.get("local_instalacao"),
                    now_iso,
                    dados.get("ip_origem", "127.0.0.1"),
                    dados.get("bateria_nivel", 100),
                    dados.get("versao_app", "1.0.0"),
                    now_iso,
                    dados.get("criado_por_usuario_id"),
                ),
            )
            totem_id = c.lastrowid
            conn.commit()
            return self.buscar_totem_por_id(totem_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            if should_close:
                conn.close()

    def buscar_totem_por_id(self, totem_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT t.*, e.razao_social as empresa_nome, e.cnpj as empresa_cnpj,
                       e.lat_sede as empresa_lat, e.lng_sede as empresa_lng
                FROM totens t
                JOIN empresas e ON e.id = t.empresa_id
                WHERE t.id = ?
                """,
                (totem_id,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def buscar_totem_por_token_hash(self, token_hash: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT t.*, e.razao_social as empresa_nome, e.cnpj as empresa_cnpj,
                       e.lat_sede as empresa_lat, e.lng_sede as empresa_lng
                FROM totens t
                JOIN empresas e ON e.id = t.empresa_id
                WHERE t.token_hash = ?
                """,
                (token_hash,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def buscar_totem_por_identificador(self, identificador_dispositivo: str) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM totens WHERE identificador_dispositivo = ?", (identificador_dispositivo,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def listar_totens(self, empresa_id: Optional[int] = None) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            if empresa_id:
                c.execute(
                    """
                    SELECT t.*, e.razao_social as empresa_nome, e.cnpj as empresa_cnpj
                    FROM totens t
                    JOIN empresas e ON e.id = t.empresa_id
                    WHERE t.empresa_id = ?
                    ORDER BY t.id DESC
                    """,
                    (empresa_id,),
                )
            else:
                c.execute(
                    """
                    SELECT t.*, e.razao_social as empresa_nome, e.cnpj as empresa_cnpj
                    FROM totens t
                    JOIN empresas e ON e.id = t.empresa_id
                    ORDER BY t.id DESC
                    """
                )
            return [dict(r) for r in c.fetchall()]
        finally:
            if should_close:
                conn.close()

    def atualizar_heartbeat_totem(
        self,
        totem_id: int,
        bateria_nivel: Optional[int],
        versao_app: Optional[str],
        ip_origem: Optional[str]
    ) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            now_iso = datetime.now().isoformat()
            c.execute(
                """
                UPDATE totens
                SET ultimo_ping_at = ?,
                    bateria_nivel = COALESCE(?, bateria_nivel),
                    versao_app = COALESCE(?, versao_app),
                    ip_origem = COALESCE(?, ip_origem)
                WHERE id = ?
                """,
                (now_iso, bateria_nivel, versao_app, ip_origem, totem_id),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            if should_close:
                conn.close()

    def revogar_totem(self, totem_id: int) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("UPDATE totens SET ativo = 0 WHERE id = ?", (totem_id,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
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
