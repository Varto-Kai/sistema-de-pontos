"""
Consultas e Operações SQL Compartilhadas (Shared Persistence Helpers — TASK-092 / TASK-132 / ADR-008).

Unifica operações transversais que antes eram duplicadas em múltiplos repositórios:
- Inserção de registros de auditoria LGPD
- Busca de dados cadastrais de colaboradores
- Resolução hierárquica de liderados por perfil (gestor / admin / colaborador)
"""
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import text

from .base import SqlRepositoryBase


def registrar_auditoria_lgpd_sql(
    conn: Optional[Any],
    usuario_id: Optional[int],
    acao: str,
    tipo_recurso: str,
    recurso_id: Optional[str] = None,
    detalhes: Optional[str] = None,
    ip_origem: str = "127.0.0.1",
) -> None:
    with SqlRepositoryBase(conn=conn)._session(write=True) as (active_conn, _):
        active_conn.execute(
            text("""
                INSERT INTO auditoria_lgpd (usuario_id, acao, tipo_recurso, recurso_id, ip_origem, detalhes, criado_em)
                VALUES (:usuario_id, :acao, :tipo_recurso, :recurso_id, :ip_origem, :detalhes, :criado_em)
            """),
            {
                "usuario_id": usuario_id,
                "acao": acao,
                "tipo_recurso": tipo_recurso,
                "recurso_id": str(recurso_id) if recurso_id is not None else None,
                "ip_origem": ip_origem,
                "detalhes": detalhes,
                "criado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        )


def buscar_colaborador_por_id_sql(conn: Optional[Any], colaborador_id: int) -> Optional[dict]:
    with SqlRepositoryBase(conn=conn)._session(write=False) as (active_conn, _):
        row = active_conn.execute(
            text("SELECT * FROM colaboradores WHERE id = :colaborador_id"),
            {"colaborador_id": colaborador_id},
        ).mappings().first()
        return dict(row) if row else None


def listar_liderados_gestor_sql(
    conn: Optional[Any],
    role: str,
    colaborador_id: Optional[int],
    incluir_desligados: bool = False,
    incluir_proprio: bool = True,
) -> List[dict]:
    with SqlRepositoryBase(conn=conn)._session(write=False) as (active_conn, _):
        status_filter = "" if incluir_desligados else "AND COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO'"

        if role in ("admin", "rh"):
            rows = active_conn.execute(
                text(f"""
                    SELECT id, nome, matricula, cargo, departamento
                    FROM colaboradores
                    WHERE 1=1 {status_filter}
                    ORDER BY nome ASC
                """)
            ).mappings().all()
            return [dict(r) for r in rows]

        cid = colaborador_id or -1
        if role == "gestor":
            if incluir_proprio:
                rows = active_conn.execute(
                    text(f"""
                        SELECT id, nome, matricula, cargo, departamento
                        FROM colaboradores
                        WHERE (gestor_id = :cid OR id = :cid) {status_filter}
                        ORDER BY nome ASC
                    """),
                    {"cid": cid},
                ).mappings().all()
            else:
                rows = active_conn.execute(
                    text(f"""
                        SELECT id, nome, matricula, cargo, departamento
                        FROM colaboradores
                        WHERE gestor_id = :cid {status_filter}
                        ORDER BY nome ASC
                    """),
                    {"cid": cid},
                ).mappings().all()
            liderados = [dict(r) for r in rows]
            if not liderados:
                # Gestor sem liderados formalmente atribuídos: fallback para outros colaboradores da empresa
                fallback_rows = active_conn.execute(
                    text(f"""
                        SELECT id, nome, matricula, cargo, departamento
                        FROM colaboradores
                        WHERE id != :cid {status_filter}
                        ORDER BY nome ASC
                    """),
                    {"cid": cid},
                ).mappings().all()
                liderados = [dict(r) for r in fallback_rows]
            return liderados

        # Colaborador comum: retorna a si mesmo
        colab = buscar_colaborador_por_id_sql(active_conn, cid)
        if colab:
            return [{
                "id": colab["id"],
                "nome": colab["nome"],
                "matricula": colab.get("matricula"),
                "cargo": colab.get("cargo"),
                "departamento": colab.get("departamento"),
            }]
        return []
