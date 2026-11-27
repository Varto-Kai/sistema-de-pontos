"""
backend/repositories/sql_totens.py: Repositório SQL concreto para Gestão de Totens (ADR-007 / ADR-008).
"""
from datetime import datetime
from typing import List, Optional

from sqlalchemy import text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql


class SqlTotensRepository(SqlRepositoryBase):
    def criar_totem(self, dados: dict) -> dict:
        with self._session(write=True) as (conn, _):
            now_iso = datetime.now().isoformat()
            totem_id = int(
                conn.execute(
                    text("""
                        INSERT INTO totens (
                            empresa_id, identificador_dispositivo, token_hash, nome,
                            local_instalacao, ativo, ultimo_ping_at, ip_origem,
                            bateria_nivel, versao_app, criado_em, criado_por_usuario_id
                        ) VALUES (
                            :empresa_id, :identificador_dispositivo, :token_hash, :nome,
                            :local_instalacao, 1, :ultimo_ping_at, :ip_origem,
                            :bateria_nivel, :versao_app, :criado_em, :criado_por_usuario_id
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": dados["empresa_id"],
                        "identificador_dispositivo": dados["identificador_dispositivo"],
                        "token_hash": dados["token_hash"],
                        "nome": dados["nome"],
                        "local_instalacao": dados.get("local_instalacao"),
                        "ultimo_ping_at": now_iso,
                        "ip_origem": dados.get("ip_origem", "127.0.0.1"),
                        "bateria_nivel": dados.get("bateria_nivel", 100),
                        "versao_app": dados.get("versao_app", "1.0.0"),
                        "criado_em": now_iso,
                        "criado_por_usuario_id": dados.get("criado_por_usuario_id"),
                    },
                ).scalar_one()
            )
        return self.buscar_totem_por_id(totem_id)

    def buscar_totem_por_id(self, totem_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT t.*, e.razao_social AS empresa_nome, e.cnpj AS empresa_cnpj,
                           e.lat_sede AS empresa_lat, e.lng_sede AS empresa_lng
                    FROM totens t
                    JOIN empresas e ON e.id = t.empresa_id
                    WHERE t.id = :totem_id
                """),
                {"totem_id": totem_id},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_totem_por_token_hash(self, token_hash: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT t.*, e.razao_social AS empresa_nome, e.cnpj AS empresa_cnpj,
                           e.lat_sede AS empresa_lat, e.lng_sede AS empresa_lng
                    FROM totens t
                    JOIN empresas e ON e.id = t.empresa_id
                    WHERE t.token_hash = :token_hash
                """),
                {"token_hash": token_hash},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_totem_por_identificador(self, identificador_dispositivo: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM totens WHERE identificador_dispositivo = :identificador"),
                {"identificador": identificador_dispositivo},
            ).mappings().first()
            return dict(row) if row else None

    def listar_totens(self, empresa_id: Optional[int] = None) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if empresa_id:
                rows = conn.execute(
                    text("""
                        SELECT t.*, e.razao_social AS empresa_nome, e.cnpj AS empresa_cnpj
                        FROM totens t
                        JOIN empresas e ON e.id = t.empresa_id
                        WHERE t.empresa_id = :empresa_id
                        ORDER BY t.id DESC
                    """),
                    {"empresa_id": empresa_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("""
                        SELECT t.*, e.razao_social AS empresa_nome, e.cnpj AS empresa_cnpj
                        FROM totens t
                        JOIN empresas e ON e.id = t.empresa_id
                        ORDER BY t.id DESC
                    """)
                ).mappings().all()
            return [dict(r) for r in rows]

    def atualizar_heartbeat_totem(
        self,
        totem_id: int,
        bateria_nivel: Optional[int],
        versao_app: Optional[str],
        ip_origem: Optional[str]
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE totens
                    SET ultimo_ping_at = :ultimo_ping_at,
                        bateria_nivel = COALESCE(:bateria_nivel, bateria_nivel),
                        versao_app = COALESCE(:versao_app, versao_app),
                        ip_origem = COALESCE(:ip_origem, ip_origem)
                    WHERE id = :totem_id
                """),
                {
                    "ultimo_ping_at": datetime.now().isoformat(),
                    "bateria_nivel": bateria_nivel,
                    "versao_app": versao_app,
                    "ip_origem": ip_origem,
                    "totem_id": totem_id,
                },
            )

    def revogar_totem(self, totem_id: int) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE totens SET ativo = 0 WHERE id = :totem_id"),
                {"totem_id": totem_id},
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
