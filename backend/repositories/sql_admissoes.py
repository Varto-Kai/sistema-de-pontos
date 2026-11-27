"""Implementação SQL concreta de `AdmissoesRepositoryPort` (Sprint 3 — TASK-090 / ADR-008)."""
from typing import Any, List, Optional

from sqlalchemy import text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlAdmissoesRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def buscar_colaborador_por_cpf(self, cpf: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM colaboradores WHERE cpf = :cpf"),
                {"cpf": cpf},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_colaborador_por_matricula(self, matricula: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM colaboradores WHERE matricula = :matricula"),
                {"matricula": matricula},
            ).mappings().first()
            return dict(row) if row else None

    def obter_empresa_padrao(self) -> dict:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM empresas ORDER BY id ASC LIMIT 1")
            ).mappings().first()
            return dict(row) if row else {"id": 1}

    def criar_processo_admissao(self, dados: dict) -> dict:
        with self._session(write=True) as (conn, _):
            new_id = int(
                conn.execute(
                    text("""
                        INSERT INTO processos_admissao (
                            empresa_id, token_hash, nome_candidato, email_candidato,
                            cargo, departamento, gestor_id, salario_proposto,
                            tipo_contrato, escala_tipo, data_inicio_prevista,
                            status, criado_por_usuario_id, expira_em, criado_em
                        ) VALUES (
                            :empresa_id, :token_hash, :nome_candidato, :email_candidato,
                            :cargo, :departamento, :gestor_id, :salario_proposto,
                            :tipo_contrato, :escala_tipo, :data_inicio_prevista,
                            'AGUARDANDO_CANDIDATO', :criado_por_usuario_id, :expira_em, :criado_em
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": dados.get("empresa_id", 1),
                        "token_hash": dados["token_hash"],
                        "nome_candidato": dados["nome_candidato"],
                        "email_candidato": dados["email_candidato"],
                        "cargo": dados["cargo"],
                        "departamento": dados.get("departamento", "Geral"),
                        "gestor_id": dados.get("gestor_id"),
                        "salario_proposto": dados.get("salario_proposto"),
                        "tipo_contrato": dados.get("tipo_contrato", "CLT"),
                        "escala_tipo": dados.get("escala_tipo", "5x2"),
                        "data_inicio_prevista": dados["data_inicio_prevista"],
                        "criado_por_usuario_id": dados.get("criado_por_usuario_id"),
                        "expira_em": dados["expira_em"],
                        "criado_em": dados["criado_em"],
                    },
                ).scalar_one()
            )
        return self.buscar_processo_por_id(new_id) or {}

    def listar_processos_admissao(self, status: Optional[str] = None) -> List[dict]:
        with self._session(write=False) as (conn, _):
            clauses = ["1=1"]
            params: dict[str, Any] = {}
            if status and status.upper() != "TODOS":
                clauses.append("status = :status")
                params["status"] = status.upper()

            rows = conn.execute(
                text(f"""
                    SELECT * FROM processos_admissao
                    WHERE {' AND '.join(clauses)}
                    ORDER BY id DESC
                """),
                params,
            ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_processo_por_id(self, processo_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM processos_admissao WHERE id = :processo_id"),
                {"processo_id": processo_id},
            ).mappings().first()
            return dict(row) if row else None

    def buscar_processo_por_token_hash(self, token_hash: str) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM processos_admissao WHERE token_hash = :token_hash"),
                {"token_hash": token_hash},
            ).mappings().first()
            return dict(row) if row else None

    def submeter_dados_candidato(
        self,
        processo_id: int,
        dados_json: str,
        docs_json: str,
        submetido_em: str,
    ) -> Optional[dict]:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE processos_admissao
                    SET dados_preenchidos_json = :dados_json,
                        documentos_enviados_json = :docs_json,
                        status = 'SUBMETIDO',
                        submetido_em = :submetido_em
                    WHERE id = :processo_id
                """),
                {
                    "dados_json": dados_json,
                    "docs_json": docs_json,
                    "submetido_em": submetido_em,
                    "processo_id": processo_id,
                },
            )
        return self.buscar_processo_por_id(processo_id)

    def efetivar_admissao_acid(
        self,
        processo_id: int,
        colab_dados: dict,
        doc_records: List[dict],
        periodo_aquisitivo_dados: dict,
        efetivado_em: str,
    ) -> dict:
        with self._session(write=True) as (conn, _):
            colab_id = int(
                conn.execute(
                    text("""
                        INSERT INTO colaboradores (
                            empresa_id, gestor_id, nome, cpf, pis, matricula, email,
                            cargo, departamento, escala_tipo, jornada_diaria_minutos,
                            horario_entrada, horario_saida_intervalo, horario_retorno_intervalo,
                            horario_saida, tolerancia_diaria_minutos, banco_horas_ativo,
                            saldo_banco_minutos, isento_ponto, regra_escala_dominical,
                            data_admissao, data_nascimento, telefone, status_contratual,
                            salario_base, tipo_contrato
                        ) VALUES (
                            :empresa_id, :gestor_id, :nome, :cpf, :pis, :matricula, :email,
                            :cargo, :departamento, :escala_tipo, :jornada_diaria_minutos,
                            :horario_entrada, :horario_saida_intervalo, :horario_retorno_intervalo,
                            :horario_saida, :tolerancia_diaria_minutos, 1,
                            0, 0, 'AUTO',
                            :data_admissao, :data_nascimento, :telefone, 'ATIVO',
                            :salario_base, :tipo_contrato
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": colab_dados["empresa_id"],
                        "gestor_id": colab_dados.get("gestor_id"),
                        "nome": colab_dados["nome"],
                        "cpf": colab_dados["cpf"],
                        "pis": colab_dados.get("pis"),
                        "matricula": colab_dados["matricula"],
                        "email": colab_dados.get("email"),
                        "cargo": colab_dados["cargo"],
                        "departamento": colab_dados["departamento"],
                        "escala_tipo": colab_dados.get("escala_tipo", "5x2"),
                        "jornada_diaria_minutos": colab_dados.get("jornada_diaria_minutos", 480),
                        "horario_entrada": colab_dados.get("horario_entrada", "08:00"),
                        "horario_saida_intervalo": colab_dados.get("horario_saida_intervalo", "12:00"),
                        "horario_retorno_intervalo": colab_dados.get("horario_retorno_intervalo", "13:00"),
                        "horario_saida": colab_dados.get("horario_saida", "17:00"),
                        "tolerancia_diaria_minutos": colab_dados.get("tolerancia_diaria_minutos", 10),
                        "data_admissao": colab_dados.get("data_admissao"),
                        "data_nascimento": colab_dados.get("data_nascimento"),
                        "telefone": colab_dados.get("telefone"),
                        "salario_base": colab_dados.get("salario_base"),
                        "tipo_contrato": colab_dados.get("tipo_contrato", "CLT"),
                    },
                ).scalar_one()
            )

            for doc in doc_records:
                conn.execute(
                    text("""
                        INSERT INTO documentos_prontuario (
                            empresa_id, colaborador_id, categoria, titulo,
                            arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes,
                            hash_sha256, visivel_colaborador, criado_por_usuario_id, criado_em
                        ) VALUES (
                            :empresa_id, :colaborador_id, :categoria, :titulo,
                            :arquivo_caminho, :arquivo_nome, :arquivo_mime, :arquivo_bytes,
                            :hash_sha256, 1, :criado_por_usuario_id, :criado_em
                        )
                    """),
                    {
                        "empresa_id": colab_dados["empresa_id"],
                        "colaborador_id": colab_id,
                        "categoria": doc.get("categoria", "ADMISSAO"),
                        "titulo": doc["titulo"],
                        "arquivo_caminho": doc["arquivo_caminho"],
                        "arquivo_nome": doc["arquivo_nome"],
                        "arquivo_mime": doc["arquivo_mime"],
                        "arquivo_bytes": doc["arquivo_bytes"],
                        "hash_sha256": doc["hash_sha256"],
                        "criado_por_usuario_id": doc.get("criado_por_usuario_id"),
                        "criado_em": efetivado_em,
                    },
                )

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
                    "colaborador_id": colab_id,
                    "inicio_periodo": periodo_aquisitivo_dados["inicio_periodo"],
                    "fim_periodo": periodo_aquisitivo_dados["fim_periodo"],
                    "dias_direito": periodo_aquisitivo_dados.get("dias_direito", 30),
                    "data_limite_concessao": periodo_aquisitivo_dados["data_limite_concessao"],
                    "status": periodo_aquisitivo_dados.get("status", "EM_AQUISICAO"),
                },
            )

            conn.execute(
                text("""
                    UPDATE processos_admissao
                    SET status = 'EFETIVADO',
                        colaborador_id = :colaborador_id,
                        efetivado_em = :efetivado_em
                    WHERE id = :processo_id
                """),
                {
                    "colaborador_id": colab_id,
                    "efetivado_em": efetivado_em,
                    "processo_id": processo_id,
                },
            )
            return {"colaborador_id": colab_id, "processo_id": processo_id}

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
