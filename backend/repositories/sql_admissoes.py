"""Implementação SQL concreta de `AdmissoesRepositoryPort` (Sprint 3 — TASK-090)."""
from datetime import datetime
from typing import List, Optional

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlAdmissoesRepository(SqlRepositoryBase):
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

    def buscar_colaborador_por_cpf(self, cpf: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM colaboradores WHERE cpf = ?", (cpf,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def buscar_colaborador_por_matricula(self, matricula: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM colaboradores WHERE matricula = ?", (matricula,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def obter_empresa_padrao(self) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM empresas LIMIT 1")
            row = c.fetchone()
            return dict(row) if row else {"id": 1}
        finally:
            if _own:
                conn.close()

    def criar_processo_admissao(self, dados: dict) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO processos_admissao (
                    empresa_id, token_hash, nome_candidato, email_candidato,
                    cargo, departamento, gestor_id, salario_proposto,
                    tipo_contrato, escala_tipo, data_inicio_prevista,
                    status, criado_por_usuario_id, expira_em, criado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dados.get("empresa_id", 1),
                    dados["token_hash"],
                    dados["nome_candidato"],
                    dados["email_candidato"],
                    dados["cargo"],
                    dados.get("departamento", "Geral"),
                    dados.get("gestor_id"),
                    dados.get("salario_proposto"),
                    dados.get("tipo_contrato", "CLT"),
                    dados.get("escala_tipo", "5x2"),
                    dados["data_inicio_prevista"],
                    "AGUARDANDO_CANDIDATO",
                    dados.get("criado_por_usuario_id"),
                    dados["expira_em"],
                    dados["criado_em"],
                ),
            )
            new_id = int(c.lastrowid or 0)
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()
        return self.buscar_processo_por_id(new_id) or {}

    def listar_processos_admissao(self, status: Optional[str] = None) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            clauses = ["1=1"]
            params: List[object] = []
            if status and status.upper() != "TODOS":
                clauses.append("status = ?")
                params.append(status.upper())

            c.execute(
                f"""
                SELECT * FROM processos_admissao
                WHERE {' AND '.join(clauses)}
                ORDER BY id DESC
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_processo_por_id(self, processo_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM processos_admissao WHERE id = ?", (processo_id,))
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def buscar_processo_por_token_hash(self, token_hash: str) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "SELECT * FROM processos_admissao WHERE token_hash = ?",
                (token_hash,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
                conn.close()

    def submeter_dados_candidato(
        self,
        processo_id: int,
        dados_json: str,
        docs_json: str,
        submetido_em: str,
    ) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE processos_admissao
                SET dados_preenchidos_json = ?,
                    documentos_enviados_json = ?,
                    status = 'SUBMETIDO',
                    submetido_em = ?
                WHERE id = ?
                """,
                (dados_json, docs_json, submetido_em, processo_id),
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
        return self.buscar_processo_por_id(processo_id)

    def efetivar_admissao_acid(
        self,
        processo_id: int,
        colab_dados: dict,
        doc_records: List[dict],
        periodo_aquisitivo_dados: dict,
        efetivado_em: str,
    ) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                INSERT INTO colaboradores (
                    empresa_id, gestor_id, nome, cpf, pis, matricula, email,
                    cargo, departamento, escala_tipo, jornada_diaria_minutos,
                    horario_entrada, horario_saida_intervalo, horario_retorno_intervalo,
                    horario_saida, tolerancia_diaria_minutos, banco_horas_ativo,
                    saldo_banco_minutos, isento_ponto, regra_escala_dominical,
                    data_admissao, data_nascimento, telefone, status_contratual,
                    salario_base, tipo_contrato
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0, 0, 'AUTO', ?, ?, ?, 'ATIVO', ?, ?)
                """,
                (
                    colab_dados["empresa_id"],
                    colab_dados.get("gestor_id"),
                    colab_dados["nome"],
                    colab_dados["cpf"],
                    colab_dados.get("pis"),
                    colab_dados["matricula"],
                    colab_dados.get("email"),
                    colab_dados["cargo"],
                    colab_dados["departamento"],
                    colab_dados.get("escala_tipo", "5x2"),
                    colab_dados.get("jornada_diaria_minutos", 480),
                    colab_dados.get("horario_entrada", "08:00"),
                    colab_dados.get("horario_saida_intervalo", "12:00"),
                    colab_dados.get("horario_retorno_intervalo", "13:00"),
                    colab_dados.get("horario_saida", "17:00"),
                    colab_dados.get("tolerancia_diaria_minutos", 10),
                    colab_dados.get("data_admissao"),
                    colab_dados.get("data_nascimento"),
                    colab_dados.get("telefone"),
                    colab_dados.get("salario_base"),
                    colab_dados.get("tipo_contrato", "CLT"),
                ),
            )
            colab_id = int(c.lastrowid or 0)

            for doc in doc_records:
                c.execute(
                    """
                    INSERT INTO documentos_prontuario (
                        empresa_id, colaborador_id, categoria, titulo,
                        arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes,
                        hash_sha256, visivel_colaborador, criado_por_usuario_id, criado_em
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        colab_dados["empresa_id"],
                        colab_id,
                        doc.get("categoria", "ADMISSAO"),
                        doc["titulo"],
                        doc["arquivo_caminho"],
                        doc["arquivo_nome"],
                        doc["arquivo_mime"],
                        doc["arquivo_bytes"],
                        doc["hash_sha256"],
                        doc.get("criado_por_usuario_id"),
                        efetivado_em,
                    ),
                )

            c.execute(
                """
                INSERT INTO periodos_aquisitivos (
                    colaborador_id, inicio_periodo, fim_periodo,
                    dias_direito, dias_gozados, dias_vendidos,
                    data_limite_concessao, status
                ) VALUES (?, ?, ?, ?, 0, 0, ?, ?)
                """,
                (
                    colab_id,
                    periodo_aquisitivo_dados["inicio_periodo"],
                    periodo_aquisitivo_dados["fim_periodo"],
                    periodo_aquisitivo_dados.get("dias_direito", 30),
                    periodo_aquisitivo_dados["data_limite_concessao"],
                    periodo_aquisitivo_dados.get("status", "EM_AQUISICAO"),
                ),
            )

            c.execute(
                """
                UPDATE processos_admissao
                SET status = 'EFETIVADO',
                    colaborador_id = ?,
                    efetivado_em = ?
                WHERE id = ?
                """,
                (colab_id, efetivado_em, processo_id),
            )
            if _own:
                conn.commit()
            return {"colaborador_id": colab_id, "processo_id": processo_id}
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
