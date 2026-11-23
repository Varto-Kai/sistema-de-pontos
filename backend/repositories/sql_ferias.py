"""Implementação SQL concreta de `FeriasRepositoryPort` (Sprint 3 — TASK-090)."""
from datetime import date, datetime, timedelta
from typing import List, Optional

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


def _add_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(month=2, day=28, year=d.year + years)


def calcular_datas_periodo_aquisitivo(
    data_admissao: Optional[str] = None,
    retroagir_se_ausente: bool = True,
) -> dict:
    """Computa início, fim aquisitivo e data limite concessiva (CLT Art. 134)."""
    hoje = date.today()
    if data_admissao and str(data_admissao).strip():
        try:
            inicio = date.fromisoformat(str(data_admissao).strip()[:10])
        except ValueError:
            inicio = hoje
    elif retroagir_se_ausente:
        inicio = _add_years(hoje, -1)
    else:
        inicio = hoje

    fim = _add_years(inicio, 1) - timedelta(days=1)
    limite = _add_years(inicio, 2) - timedelta(days=1)
    status = "DISPONIVEL" if fim < hoje else "EM_AQUISICAO"
    return {
        "inicio_periodo": inicio.isoformat(),
        "fim_periodo": fim.isoformat(),
        "data_limite_concessao": limite.isoformat(),
        "dias_direito": 30,
        "status": status,
    }


class SqlFeriasRepository(SqlRepositoryBase):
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

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            if role == "admin":
                c.execute(
                    "SELECT * FROM colaboradores WHERE COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome"
                )
            elif role == "gestor":
                c.execute(
                    "SELECT * FROM colaboradores WHERE (gestor_id = ? OR id = ?) AND COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome",
                    (colaborador_id, colaborador_id),
                )
            else:
                c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def listar_periodos_aquisitivos(self, colaborador_id: int) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT * FROM periodos_aquisitivos
                WHERE colaborador_id = ?
                ORDER BY inicio_periodo ASC, id ASC
                """,
                (colaborador_id,),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def garantir_periodo_aquisitivo_atual(
        self, colaborador_id: int, data_admissao: Optional[str] = None
    ) -> List[dict]:
        existentes = self.listar_periodos_aquisitivos(colaborador_id)
        if existentes:
            return existentes

        datas = calcular_datas_periodo_aquisitivo(
            data_admissao=data_admissao,
            retroagir_se_ausente=(data_admissao is None),
        )
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO periodos_aquisitivos (
                    colaborador_id, inicio_periodo, fim_periodo,
                    dias_direito, dias_gozados, dias_vendidos,
                    data_limite_concessao, status
                ) VALUES (?, ?, ?, ?, 0, 0, ?, ?)
                """,
                (
                    colaborador_id,
                    datas["inicio_periodo"],
                    datas["fim_periodo"],
                    datas["dias_direito"],
                    datas["data_limite_concessao"],
                    datas["status"],
                ),
            )
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()
        return self.listar_periodos_aquisitivos(colaborador_id)

    def buscar_periodo_aquisitivo(self, periodo_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM periodos_aquisitivos WHERE id = ?", (periodo_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def listar_solicitacoes_ferias(
        self,
        colaborador_ids: Optional[List[int]] = None,
        status: Optional[str] = None,
        periodo_aquisitivo_id: Optional[int] = None,
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            clauses = ["1=1"]
            params: List[object] = []
            if colaborador_ids is not None:
                if not colaborador_ids:
                    return []
                ph = ", ".join(["?"] * len(colaborador_ids))
                clauses.append(f"s.colaborador_id IN ({ph})")
                params.extend(colaborador_ids)
            if status and status.upper() != "TODOS":
                clauses.append("s.status = ?")
                params.append(status.upper())
            if periodo_aquisitivo_id is not None:
                clauses.append("s.periodo_aquisitivo_id = ?")
                params.append(periodo_aquisitivo_id)

            c.execute(
                f"""
                SELECT
                    s.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.cargo,
                    c.escala_tipo,
                    p.inicio_periodo,
                    p.fim_periodo,
                    p.data_limite_concessao
                FROM solicitacoes_ferias s
                JOIN colaboradores c ON s.colaborador_id = c.id
                JOIN periodos_aquisitivos p ON s.periodo_aquisitivo_id = p.id
                WHERE {' AND '.join(clauses)}
                ORDER BY s.data_inicio DESC, s.id DESC
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_solicitacao_ferias(self, solicitacao_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT
                    s.*,
                    c.nome AS colaborador_nome,
                    c.matricula AS colaborador_matricula,
                    c.departamento,
                    c.gestor_id,
                    p.inicio_periodo,
                    p.fim_periodo,
                    p.data_limite_concessao
                FROM solicitacoes_ferias s
                JOIN colaboradores c ON s.colaborador_id = c.id
                JOIN periodos_aquisitivos p ON s.periodo_aquisitivo_id = p.id
                WHERE s.id = ?
                """,
                (solicitacao_id,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def criar_solicitacao_ferias(self, dados: dict) -> int:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO solicitacoes_ferias (
                    colaborador_id, periodo_aquisitivo_id, data_inicio, data_fim,
                    dias_solicitados, abono_pecuniario, dias_abono, adiantamento_13,
                    status, alerta_dobro_clt, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados["colaborador_id"],
                    dados["periodo_aquisitivo_id"],
                    dados["data_inicio"],
                    dados["data_fim"],
                    dados["dias_solicitados"],
                    dados.get("abono_pecuniario", 0),
                    dados.get("dias_abono", 0),
                    dados.get("adiantamento_13", 0),
                    dados.get("status", "PENDENTE_GESTOR"),
                    dados.get("alerta_dobro_clt", 0),
                    dados["criado_em"],
                ),
            )
            new_id = int(c.lastrowid or 0)
            if _own:
                conn.commit()
            return new_id
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()

    def atualizar_status_solicitacao_ferias(
        self,
        solicitacao_id: int,
        status: str,
        aprovado_por_usuario_id: int,
        justificativa_decisao: Optional[str],
        decidido_em: str,
    ) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE solicitacoes_ferias
                SET status = ?,
                    aprovado_por_usuario_id = ?,
                    justificativa_decisao = ?,
                    decidido_em = ?
                WHERE id = ?
                """,
                (
                    status,
                    aprovado_por_usuario_id,
                    justificativa_decisao,
                    decidido_em,
                    solicitacao_id,
                ),
            )
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()
        return self.buscar_solicitacao_ferias(solicitacao_id)

    def consumir_dias_periodo_aquisitivo(
        self, periodo_id: int, dias_gozados_add: int, dias_vendidos_add: int
    ) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM periodos_aquisitivos WHERE id = ?", (periodo_id,))
            row = c.fetchone()
            if not row:
                return None
            atual = dict(row)
            novo_gozado = int(atual.get("dias_gozados") or 0) + int(dias_gozados_add)
            novo_vendido = int(atual.get("dias_vendidos") or 0) + int(dias_vendidos_add)
            direito = int(atual.get("dias_direito") or 30)
            novo_status = "QUITADO" if (novo_gozado + novo_vendido) >= direito else "PARCIAL"

            c.execute(
                """
                UPDATE periodos_aquisitivos
                SET dias_gozados = ?, dias_vendidos = ?, status = ?
                WHERE id = ?
                """,
                (novo_gozado, novo_vendido, novo_status, periodo_id),
            )
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()
        return self.buscar_periodo_aquisitivo(periodo_id)

    def atualizar_status_contratual_colaborador(
        self, colaborador_id: int, status_contratual: str
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "UPDATE colaboradores SET status_contratual = ? WHERE id = ?",
                (status_contratual, colaborador_id),
            )
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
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
