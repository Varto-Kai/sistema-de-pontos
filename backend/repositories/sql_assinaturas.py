"""Implementação SQL concreta de `AssinaturasRepositoryPort` (Sprint 2 — TASK-089 / ADR-008)."""
from typing import Any, List, Optional

from sqlalchemy import bindparam, text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlAssinaturasRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def obter_competencia(self, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM competencias WHERE mes_ano = :mes_ano"),
                {"mes_ano": mes_ano},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def listar_liderados_gestor(self, role: str, colaborador_id: Optional[int]) -> List[dict]:
        with self._session(write=False) as (conn, _):
            if role == "admin":
                rows = conn.execute(
                    text("SELECT id, nome, matricula, cargo, departamento, email, gestor_id FROM colaboradores WHERE COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome")
                ).mappings().all()
            elif role == "gestor":
                rows = conn.execute(
                    text("SELECT id, nome, matricula, cargo, departamento, email, gestor_id FROM colaboradores WHERE gestor_id = :colaborador_id AND COALESCE(status_contratual, 'ATIVO') != 'DESLIGADO' ORDER BY nome"),
                    {"colaborador_id": colaborador_id},
                ).mappings().all()
            else:
                rows = conn.execute(
                    text("SELECT id, nome, matricula, cargo, departamento, email, gestor_id FROM colaboradores WHERE id = :colaborador_id"),
                    {"colaborador_id": colaborador_id},
                ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_ultimo_espelho_colaborador(self, colaborador_id: int, mes_ano: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT
                        *,
                        COALESCE(
                            status_assinatura,
                            CASE
                                WHEN COALESCE(assinado_gestor, 0) = 1 THEN 'HOMOLOGADO'
                                WHEN COALESCE(assinado_colaborador, 0) = 1 THEN 'AGUARDANDO_GESTOR'
                                ELSE 'AGUARDANDO_COLABORADOR'
                            END
                        ) AS status_assinatura_calc
                    FROM espelho_mensal
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano
                    ORDER BY versao DESC LIMIT 1
                """),
                {"colaborador_id": colaborador_id, "mes_ano": mes_ano},
            ).mappings().first()
            if not row:
                return None
            d = dict(row)
            d["status_assinatura"] = d.pop("status_assinatura_calc")
            return d

    def listar_versoes_espelho_colaborador(self, colaborador_id: int, mes_ano: str) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT * FROM espelho_mensal
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano
                    ORDER BY versao ASC
                """),
                {"colaborador_id": colaborador_id, "mes_ano": mes_ano},
            ).mappings().all()
            return [dict(r) for r in rows]

    def registrar_contestacao_espelho(
        self, colaborador_id: int, mes_ano: str, versao: int, motivo: str
    ) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE espelho_mensal
                    SET status_assinatura = 'CONTESTADO',
                        motivo_contestacao = :motivo
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano AND versao = :versao
                """),
                {
                    "motivo": motivo,
                    "colaborador_id": colaborador_id,
                    "mes_ano": mes_ano,
                    "versao": versao,
                },
            )
        return self.buscar_ultimo_espelho_colaborador(colaborador_id, mes_ano)

    def criar_versao_retificada_espelho(
        self,
        colaborador_id: int,
        mes_ano: str,
        nova_versao: int,
        totais: dict,
        atualizado_por: str,
        atualizado_em: str,
    ) -> dict:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    INSERT INTO espelho_mensal (
                        colaborador_id, mes_ano, versao,
                        total_horas_trabalhadas, total_horas_extras_50,
                        total_horas_extras_100, total_adicional_noturno,
                        saldo_mes_minutos, assinado_colaborador, assinado_gestor,
                        status_assinatura, status
                    ) VALUES (
                        :colaborador_id, :mes_ano, :nova_versao,
                        :total_horas_trabalhadas, :total_horas_extras_50,
                        :total_horas_extras_100, :total_adicional_noturno,
                        :saldo_mes_minutos, 0, 0,
                        'AGUARDANDO_COLABORADOR', 'FECHADO'
                    )
                """),
                {
                    "colaborador_id": colaborador_id,
                    "mes_ano": mes_ano,
                    "nova_versao": nova_versao,
                    "total_horas_trabalhadas": totais.get("trabalhado_formatado", "00:00"),
                    "total_horas_extras_50": totais.get("he_50_formatado", "00:00"),
                    "total_horas_extras_100": totais.get("he_100_formatado", "00:00"),
                    "total_adicional_noturno": totais.get("noturno_formatado", "00:00"),
                    "saldo_mes_minutos": totais.get("saldo_banco_minutos", 0),
                },
            )
        return self.buscar_ultimo_espelho_colaborador(colaborador_id, mes_ano) or {}

    def listar_painel_assinaturas(
        self, mes_ano: str, liderados_ids: Optional[List[int]] = None
    ) -> List[dict]:
        if liderados_ids is not None and not liderados_ids:
            return []

        with self._session(write=False) as (conn, _):
            clauses = ["COALESCE(c.status_contratual, 'ATIVO') != 'DESLIGADO'"]
            params: dict[str, Any] = {}
            if liderados_ids is not None:
                clauses.append("c.id IN :liderados_ids")
                params["liderados_ids"] = list(liderados_ids)

            stmt = text(f"""
                SELECT id, nome, matricula, cargo, departamento, email, gestor_id
                FROM colaboradores c
                WHERE {' AND '.join(clauses)}
                ORDER BY c.nome ASC
            """)
            if liderados_ids is not None:
                stmt = stmt.bindparams(bindparam("liderados_ids", expanding=True))

            colabs = [dict(r) for r in conn.execute(stmt, params).mappings().all()]

            espelhos = conn.execute(
                text("""
                    SELECT * FROM espelho_mensal
                    WHERE mes_ano = :mes_ano
                    ORDER BY colaborador_id ASC, versao DESC
                """),
                {"mes_ano": mes_ano},
            ).mappings().all()

            latest_by_colab = {}
            versions_count = {}
            for row in espelhos:
                d = dict(row)
                cid = int(d["colaborador_id"])
                versions_count[cid] = versions_count.get(cid, 0) + 1
                if cid not in latest_by_colab:
                    latest_by_colab[cid] = d

            items = []
            for colab in colabs:
                cid = int(colab["id"])
                esp = latest_by_colab.get(cid)
                if esp:
                    assinado_colab = bool(esp.get("assinado_colaborador"))
                    assinado_gestor = bool(esp.get("assinado_gestor"))
                    status_ass = esp.get("status_assinatura") or (
                        "HOMOLOGADO"
                        if assinado_gestor
                        else "AGUARDANDO_GESTOR"
                        if assinado_colab
                        else "AGUARDANDO_COLABORADOR"
                    )
                    items.append({
                        "colaborador_id": cid,
                        "nome": colab["nome"],
                        "matricula": colab["matricula"],
                        "cargo": colab["cargo"],
                        "departamento": colab["departamento"],
                        "email": colab.get("email"),
                        "versao": int(esp.get("versao") or 1),
                        "total_versoes": versions_count.get(cid, 1),
                        "espelho_status": esp.get("status", "ABERTO"),
                        "status_assinatura": status_ass,
                        "assinado_colaborador": assinado_colab,
                        "data_assinatura": esp.get("data_assinatura"),
                        "hash_integridade_espelho": esp.get("hash_integridade_espelho"),
                        "assinado_gestor": assinado_gestor,
                        "data_assinatura_gestor": esp.get("data_assinatura_gestor"),
                        "hash_contra_assinatura": esp.get("hash_contra_assinatura"),
                        "motivo_contestacao": esp.get("motivo_contestacao"),
                    })
                else:
                    items.append({
                        "colaborador_id": cid,
                        "nome": colab["nome"],
                        "matricula": colab["matricula"],
                        "cargo": colab["cargo"],
                        "departamento": colab["departamento"],
                        "email": colab.get("email"),
                        "versao": 1,
                        "total_versoes": 0,
                        "espelho_status": "ABERTO",
                        "status_assinatura": "AGUARDANDO_FECHAMENTO",
                        "assinado_colaborador": False,
                        "data_assinatura": None,
                        "hash_integridade_espelho": None,
                        "assinado_gestor": False,
                        "data_assinatura_gestor": None,
                        "hash_contra_assinatura": None,
                        "motivo_contestacao": None,
                    })
            return items

    def salvar_contra_assinatura_gestor(
        self,
        colaborador_id: int,
        mes_ano: str,
        versao: int,
        gestor_usuario_id: int,
        data_assinatura_gestor: str,
        ip_assinatura_gestor: str,
        hash_contra_assinatura: str,
    ) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE espelho_mensal
                    SET assinado_gestor = 1,
                        gestor_usuario_id = :gestor_usuario_id,
                        data_assinatura_gestor = :data_assinatura_gestor,
                        ip_assinatura_gestor = :ip_assinatura_gestor,
                        hash_contra_assinatura = :hash_contra_assinatura,
                        status_assinatura = 'HOMOLOGADO'
                    WHERE colaborador_id = :colaborador_id AND mes_ano = :mes_ano AND versao = :versao
                """),
                {
                    "gestor_usuario_id": gestor_usuario_id,
                    "data_assinatura_gestor": data_assinatura_gestor,
                    "ip_assinatura_gestor": ip_assinatura_gestor,
                    "hash_contra_assinatura": hash_contra_assinatura,
                    "colaborador_id": colaborador_id,
                    "mes_ano": mes_ano,
                    "versao": versao,
                },
            )
        return self.buscar_ultimo_espelho_colaborador(colaborador_id, mes_ano)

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
