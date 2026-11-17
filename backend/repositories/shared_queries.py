"""
Consultas e Operações SQL Compartilhadas (Shared Persistence Helpers — TASK-092).

Unifica operações transversais que antes eram duplicadas em múltiplos repositórios:
- Inserção de registros de auditoria LGPD
- Busca de dados cadastrais de colaboradores
- Resolução hierárquica de liderados por perfil (gestor / admin / colaborador)
"""
from datetime import datetime
from typing import Optional, List, Any
from ..database import get_connection


def registrar_auditoria_lgpd_sql(
    conn: Optional[Any],
    usuario_id: Optional[int],
    acao: str,
    tipo_recurso: str,
    recurso_id: Optional[str] = None,
    detalhes: Optional[str] = None,
    ip_origem: str = "127.0.0.1",
) -> None:
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True
    try:
        c = conn.cursor()
        c.execute(
            """
            INSERT INTO auditoria_lgpd (usuario_id, acao, tipo_recurso, recurso_id, ip_origem, detalhes, criado_em)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                usuario_id,
                acao,
                tipo_recurso,
                str(recurso_id) if recurso_id is not None else None,
                ip_origem,
                detalhes,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
    finally:
        if should_close:
            conn.close()


def buscar_colaborador_por_id_sql(conn: Optional[Any], colaborador_id: int) -> Optional[dict]:
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        row = c.fetchone()
        return dict(row) if row else None
    finally:
        if should_close:
            conn.close()


def listar_liderados_gestor_sql(
    conn: Optional[Any],
    role: str,
    colaborador_id: Optional[int],
    incluir_desligados: bool = False,
    incluir_proprio: bool = True,
) -> List[dict]:
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True
    try:
        c = conn.cursor()
        status_filter = "" if incluir_desligados else "AND COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO'"

        if role in ("admin", "rh"):
            c.execute(
                f"""
                SELECT id, nome, matricula, cargo, departamento, saldo_banco_minutos, escala_tipo, horario_entrada, horario_saida
                FROM colaboradores
                WHERE 1=1 {status_filter}
                ORDER BY nome ASC
                """
            )
            return [dict(r) for r in c.fetchall()]

        cid = colaborador_id or -1
        if role == "gestor":
            if incluir_proprio:
                c.execute(
                    f"""
                    SELECT id, nome, matricula, cargo, departamento, saldo_banco_minutos, escala_tipo, horario_entrada, horario_saida
                    FROM colaboradores
                    WHERE (gestor_id = ? OR id = ?) {status_filter}
                    ORDER BY nome ASC
                    """,
                    (cid, cid),
                )
            else:
                c.execute(
                    f"""
                    SELECT id, nome, matricula, cargo, departamento, saldo_banco_minutos, escala_tipo, horario_entrada, horario_saida
                    FROM colaboradores
                    WHERE gestor_id = ? {status_filter}
                    ORDER BY nome ASC
                    """,
                    (cid,),
                )
            liderados = [dict(r) for r in c.fetchall()]
            if not liderados:
                # Gestor sem liderados formalmente atribuídos: fallback para outros colaboradores da empresa
                c.execute(
                    f"""
                    SELECT id, nome, matricula, cargo, departamento, saldo_banco_minutos, escala_tipo, horario_entrada, horario_saida
                    FROM colaboradores
                    WHERE id != ? {status_filter}
                    ORDER BY nome ASC
                    """,
                    (cid,),
                )
                liderados = [dict(r) for r in c.fetchall()]
            return liderados

        # Colaborador comum: retorna a si mesmo
        colab = buscar_colaborador_por_id_sql(conn, cid)
        if colab:
            return [{
                "id": colab["id"],
                "nome": colab["nome"],
                "matricula": colab.get("matricula"),
                "cargo": colab.get("cargo"),
                "departamento": colab.get("departamento"),
                "saldo_banco_minutos": colab.get("saldo_banco_minutos", 0),
                "escala_tipo": colab.get("escala_tipo", "5x2"),
                "horario_entrada": colab.get("horario_entrada", "08:00"),
                "horario_saida": colab.get("horario_saida", "17:00"),
            }]
        return []
    finally:
        if should_close:
            conn.close()
