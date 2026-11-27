"""Implementação SQL concreta de `FeriasRepositoryPort` (Sprint 3 — TASK-090 / ADR-008)."""
from datetime import date, timedelta
from typing import Any, List, Optional

from sqlalchemy import bindparam, text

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
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if role == "admin":
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome")
                ).mappings().all()
            elif role == "gestor":
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE (gestor_id = :cid OR id = :cid) AND COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome"),
                    {"cid": colaborador_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("SELECT * FROM colaboradores WHERE id = :cid"),
                    {"cid": colaborador_id},
                ).mappings().all()
            return [dict(r) for r in rows]

    def listar_periodos_aquisitivos(self, colaborador_id: int) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT * FROM periodos_aquisitivos
                    WHERE colaborador_id = :colaborador_id
                    ORDER BY inicio_periodo ASC, id ASC
                """),
                {"colaborador_id": colaborador_id},
            ).mappings().all()
            return [dict(r) for r in rows]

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
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO periodos_aquisitivos (
                        colaborador_id, inicio_periodo, fim_periodo,
                        dias_direito, dias_gozados, dias_vendidos,
                        data_limite_concessao, status
                    ) VALUES (
                        :colaborador_id, :inicio_periodo, :fim_periodo,
                        :dias_direito, 0, 0,
                        :data_limite_concessao, :status
                    )
                """),
                {
                    "colaborador_id": colaborador_id,
                    "inicio_periodo": datas["inicio_periodo"],
                    "fim_periodo": datas["fim_periodo"],
                    "dias_direito": datas["dias_direito"],
                    "data_limite_concessao": datas["data_limite_concessao"],
                    "status": datas["status"],
                },
            )
        return self.listar_periodos_aquisitivos(colaborador_id)

    def buscar_periodo_aquisitivo(self, periodo_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM periodos_aquisitivos WHERE id = :periodo_id"),
                {"periodo_id": periodo_id},
            ).mappings().first()
            return dict(row) if row else None

    def listar_solicitacoes_ferias(
        self,
        colaborador_ids: Optional[List[int]] = None,
        status: Optional[str] = None,
        periodo_aquisitivo_id: Optional[int] = None,
    ) -> List[dict]:
        if colaborador_ids is not None and not colaborador_ids:
            return []

        clauses = ["1=1"]
        params: dict[str, Any] = {}
        if colaborador_ids is not None:
            clauses.append("s.colaborador_id IN :colaborador_ids")
            params["colaborador_ids"] = list(colaborador_ids)
        if status and status.upper() != "TODOS":
            clauses.append("s.status = :status")
            params["status"] = status.upper()
        if periodo_aquisitivo_id is not None:
            clauses.append("s.periodo_aquisitivo_id = :periodo_aquisitivo_id")
            params["periodo_aquisitivo_id"] = periodo_aquisitivo_id

        stmt = text(f"""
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
        """)
        if colaborador_ids is not None:
            stmt = stmt.bindparams(bindparam("colaborador_ids", expanding=True))

        with self._session(write=False) as (conn, _):
            return [dict(r) for r in conn.execute(stmt, params).mappings().all()]

    def buscar_solicitacao_ferias(self, solicitacao_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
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
                    WHERE s.id = :solicitacao_id
                """),
                {"solicitacao_id": solicitacao_id},
            ).mappings().first()
            return dict(row) if row else None

    def criar_solicitacao_ferias(self, dados: dict) -> int:
        with self._session(write=True) as (conn, _):
            return int(
                conn.execute(
                    text("""
                        INSERT INTO solicitacoes_ferias (
                            colaborador_id, periodo_aquisitivo_id, data_inicio, data_fim,
                            dias_solicitados, abono_pecuniario, dias_abono, adiantamento_13,
                            status, alerta_dobro_clt, criado_em
                        ) VALUES (
                            :colaborador_id, :periodo_aquisitivo_id, :data_inicio, :data_fim,
                            :dias_solicitados, :abono_pecuniario, :dias_abono, :adiantamento_13,
                            :status, :alerta_dobro_clt, :criado_em
                        )
                        RETURNING id
                    """),
                    {
                        "colaborador_id": dados["colaborador_id"],
                        "periodo_aquisitivo_id": dados["periodo_aquisitivo_id"],
                        "data_inicio": dados["data_inicio"],
                        "data_fim": dados["data_fim"],
                        "dias_solicitados": dados["dias_solicitados"],
                        "abono_pecuniario": dados.get("abono_pecuniario", 0),
                        "dias_abono": dados.get("dias_abono", 0),
                        "adiantamento_13": dados.get("adiantamento_13", 0),
                        "status": dados.get("status", "PENDENTE_GESTOR"),
                        "alerta_dobro_clt": dados.get("alerta_dobro_clt", 0),
                        "criado_em": dados["criado_em"],
                    },
                ).scalar_one()
            )

    def atualizar_status_solicitacao_ferias(
        self,
        solicitacao_id: int,
        status: str,
        aprovado_por_usuario_id: int,
        justificativa_decisao: Optional[str],
        decidido_em: str,
    ) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE solicitacoes_ferias
                    SET status = :status,
                        aprovado_por_usuario_id = :aprovado_por_usuario_id,
                        justificativa_decisao = :justificativa_decisao,
                        decidido_em = :decidido_em
                    WHERE id = :solicitacao_id
                """),
                {
                    "status": status,
                    "aprovado_por_usuario_id": aprovado_por_usuario_id,
                    "justificativa_decisao": justificativa_decisao,
                    "decidido_em": decidido_em,
                    "solicitacao_id": solicitacao_id,
                },
            )
        return self.buscar_solicitacao_ferias(solicitacao_id)

    def consumir_dias_periodo_aquisitivo(
        self, periodo_id: int, dias_gozados_add: int, dias_vendidos_add: int
    ) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM periodos_aquisitivos WHERE id = :periodo_id"),
                {"periodo_id": periodo_id},
            ).mappings().first()
            if not row:
                return None
            atual = dict(row)
            novo_gozado = int(atual.get("dias_gozados") or 0) + int(dias_gozados_add)
            novo_vendido = int(atual.get("dias_vendidos") or 0) + int(dias_vendidos_add)
            direito = int(atual.get("dias_direito") or 30)
            novo_status = "QUITADO" if (novo_gozado + novo_vendido) >= direito else "PARCIAL"

            conn.execute(
                text("""
                    UPDATE periodos_aquisitivos
                    SET dias_gozados = :novo_gozado, dias_vendidos = :novo_vendido, status = :novo_status
                    WHERE id = :periodo_id
                """),
                {
                    "novo_gozado": novo_gozado,
                    "novo_vendido": novo_vendido,
                    "novo_status": novo_status,
                    "periodo_id": periodo_id,
                },
            )
        return self.buscar_periodo_aquisitivo(periodo_id)

    def atualizar_status_contratual_colaborador(
        self, colaborador_id: int, status_contratual: str
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE colaboradores SET status_contratual = :status_contratual WHERE id = :colaborador_id"),
                {"status_contratual": status_contratual, "colaborador_id": colaborador_id},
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
