"""Implementação SQL concreta de `ColaboradoresRepositoryPort` (Sprint 1 — TASK-088 / ADR-008)."""
from datetime import datetime
from typing import Any, List, Optional

from sqlalchemy import text

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlColaboradoresRepository(SqlRepositoryBase):
    def __init__(self, conn=None):
        super().__init__(conn=conn)
        self._in_tx = False

    def buscar_colaborador_por_id(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            return buscar_colaborador_por_id_sql(conn, colaborador_id)

    def listar_colaboradores_filtrados(
        self,
        role: str,
        usuario_colaborador_id: Optional[int],
        status: Optional[str] = None,
        departamento: Optional[str] = None,
        busca: Optional[str] = None,
    ) -> List[dict]:
        with self._session(write=False) as (conn, _):
            clauses: List[str] = []
            params: dict[str, Any] = {}

            if role == "colaborador":
                clauses.append("c.id = :role_cid")
                params["role_cid"] = usuario_colaborador_id or -1
            elif role == "gestor":
                clauses.append("(c.gestor_id = :role_cid OR c.id = :role_cid)")
                params["role_cid"] = usuario_colaborador_id or -1

            if status and status.upper() != "TODOS":
                clauses.append("COALESCE(c.status_contratual, 'ATIVO') = :status")
                params["status"] = status.upper()

            if departamento and departamento.upper() != "TODOS":
                clauses.append("LOWER(c.departamento) = LOWER(:departamento)")
                params["departamento"] = departamento.strip()

            if busca and busca.strip():
                params["busca_like"] = f"%{busca.strip().lower()}%"
                digits = "".join(ch for ch in busca if ch.isdigit())
                if digits:
                    params["busca_cpf"] = f"%{digits}%"
                    clauses.append(
                        "(LOWER(c.nome) LIKE :busca_like OR LOWER(COALESCE(c.matricula, '')) LIKE :busca_like OR c.cpf LIKE :busca_cpf OR LOWER(COALESCE(c.email, '')) LIKE :busca_like)"
                    )
                else:
                    clauses.append(
                        "(LOWER(c.nome) LIKE :busca_like OR LOWER(COALESCE(c.matricula, '')) LIKE :busca_like OR LOWER(COALESCE(c.email, '')) LIKE :busca_like)"
                    )

            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            rows = conn.execute(
                text(f"""
                    SELECT
                        c.*,
                        COALESCE(c.status_contratual, 'ATIVO') AS status_contratual,
                        COALESCE(c.tipo_contrato, 'CLT') AS tipo_contrato,
                        g.nome AS gestor_nome,
                        u.id AS usuario_id,
                        u.role AS usuario_role,
                        u.ativo AS usuario_ativo
                    FROM colaboradores c
                    LEFT JOIN colaboradores g ON c.gestor_id = g.id
                    LEFT JOIN usuarios u ON u.colaborador_id = c.id
                    {where_sql}
                    ORDER BY c.nome ASC, c.id ASC
                """),
                params,
            ).mappings().all()
            return [dict(r) for r in rows]

    def buscar_colaborador_detalhe(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("""
                    SELECT
                        c.*,
                        COALESCE(c.status_contratual, 'ATIVO') AS status_contratual,
                        COALESCE(c.tipo_contrato, 'CLT') AS tipo_contrato,
                        e.razao_social AS empresa_nome,
                        g.nome AS gestor_nome,
                        u.id AS usuario_id,
                        u.role AS usuario_role,
                        u.ativo AS usuario_ativo
                    FROM colaboradores c
                    LEFT JOIN empresas e ON c.empresa_id = e.id
                    LEFT JOIN colaboradores g ON c.gestor_id = g.id
                    LEFT JOIN usuarios u ON u.colaborador_id = c.id
                    WHERE c.id = :colaborador_id
                """),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            return dict(row) if row else None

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

    def criar_colaborador(self, data: dict) -> int:
        with self._session(write=True) as (conn, _):
            colab_id = int(
                conn.execute(
                    text("""
                        INSERT INTO colaboradores (
                            empresa_id, gestor_id, nome, cpf, pis, matricula, email,
                            cargo, departamento, escala_tipo, jornada_diaria_minutos,
                            horario_entrada, horario_saida_intervalo, horario_retorno_intervalo,
                            horario_saida, tolerancia_diaria_minutos, banco_horas_ativo,
                            saldo_banco_minutos, isento_ponto, genero, regra_escala_dominical,
                            data_admissao, data_nascimento, telefone, status_contratual,
                            data_desligamento, salario_base, tipo_contrato
                        ) VALUES (
                            :empresa_id, :gestor_id, :nome, :cpf, :pis, :matricula, :email,
                            :cargo, :departamento, :escala_tipo, :jornada_diaria_minutos,
                            :horario_entrada, :horario_saida_intervalo, :horario_retorno_intervalo,
                            :horario_saida, :tolerancia_diaria_minutos, :banco_horas_ativo,
                            0, :isento_ponto, :genero, :regra_escala_dominical,
                            :data_admissao, :data_nascimento, :telefone, :status_contratual,
                            :data_desligamento, :salario_base, :tipo_contrato
                        )
                        RETURNING id
                    """),
                    {
                        "empresa_id": data["empresa_id"],
                        "gestor_id": data.get("gestor_id"),
                        "nome": data["nome"],
                        "cpf": data["cpf"],
                        "pis": data.get("pis"),
                        "matricula": data["matricula"],
                        "email": data.get("email"),
                        "cargo": data["cargo"],
                        "departamento": data["departamento"],
                        "escala_tipo": data.get("escala_tipo", "5x2"),
                        "jornada_diaria_minutos": data.get("jornada_diaria_minutos", 480),
                        "horario_entrada": data.get("horario_entrada", "08:00"),
                        "horario_saida_intervalo": data.get("horario_saida_intervalo", "12:00"),
                        "horario_retorno_intervalo": data.get("horario_retorno_intervalo", "13:00"),
                        "horario_saida": data.get("horario_saida", "17:00"),
                        "tolerancia_diaria_minutos": data.get("tolerancia_diaria_minutos", 10),
                        "banco_horas_ativo": data.get("banco_horas_ativo", 1),
                        "isento_ponto": data.get("isento_ponto", 0),
                        "genero": data.get("genero"),
                        "regra_escala_dominical": data.get("regra_escala_dominical", "AUTO"),
                        "data_admissao": data.get("data_admissao"),
                        "data_nascimento": data.get("data_nascimento"),
                        "telefone": data.get("telefone"),
                        "status_contratual": data.get("status_contratual", "ATIVO"),
                        "data_desligamento": data.get("data_desligamento"),
                        "salario_base": data.get("salario_base"),
                        "tipo_contrato": data.get("tipo_contrato", "CLT"),
                    },
                ).scalar_one()
            )
            from .sql_ferias import calcular_datas_periodo_aquisitivo

            pa_datas = calcular_datas_periodo_aquisitivo(
                data_admissao=data.get("data_admissao"),
                retroagir_se_ausente=False,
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
                    "inicio_periodo": pa_datas["inicio_periodo"],
                    "fim_periodo": pa_datas["fim_periodo"],
                    "dias_direito": pa_datas["dias_direito"],
                    "data_limite_concessao": pa_datas["data_limite_concessao"],
                    "status": pa_datas["status"],
                },
            )
            return colab_id

    def atualizar_colaborador(self, colaborador_id: int, data: dict) -> Optional[dict]:
        allowed_fields = (
            "gestor_id",
            "nome",
            "pis",
            "email",
            "cargo",
            "departamento",
            "escala_tipo",
            "jornada_diaria_minutos",
            "horario_entrada",
            "horario_saida_intervalo",
            "horario_retorno_intervalo",
            "horario_saida",
            "tolerancia_diaria_minutos",
            "banco_horas_ativo",
            "isento_ponto",
            "genero",
            "regra_escala_dominical",
            "data_admissao",
            "data_nascimento",
            "telefone",
            "salario_base",
            "tipo_contrato",
        )
        updates = [(k, data[k]) for k in allowed_fields if k in data]
        if not updates:
            return self.buscar_colaborador_detalhe(colaborador_id)

        with self._session(write=True) as (conn, _):
            set_sql = ", ".join(f"{k} = :{k}" for k, _ in updates)
            params: dict[str, Any] = {k: v for k, v in updates}
            params["colaborador_id"] = colaborador_id
            conn.execute(text(f"UPDATE colaboradores SET {set_sql} WHERE id = :colaborador_id"), params)
        return self.buscar_colaborador_detalhe(colaborador_id)

    def alterar_status_colaborador(
        self, colaborador_id: int, novo_status: str, data_desligamento: Optional[str] = None
    ) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("""
                    UPDATE colaboradores
                    SET status_contratual = :novo_status,
                        data_desligamento = CASE WHEN :novo_status = 'DESLIGADO' THEN :data_desligamento ELSE NULL END
                    WHERE id = :colaborador_id
                """),
                {
                    "novo_status": novo_status,
                    "data_desligamento": data_desligamento,
                    "colaborador_id": colaborador_id,
                },
            )

    def revogar_acessos_colaborador(self, colaborador_id: int) -> dict:
        with self._session(write=True) as (conn, _):
            usuario_row = conn.execute(
                text("SELECT id, email, ativo, token_version FROM usuarios WHERE colaborador_id = :colaborador_id"),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            usuario_revogado = False
            nova_tv = None
            u_dict = dict(usuario_row) if usuario_row else None
            if u_dict:
                nova_tv = int(u_dict.get("token_version") or 1) + 1
                conn.execute(
                    text("UPDATE usuarios SET ativo = 0, token_version = :nova_tv WHERE id = :uid"),
                    {"nova_tv": nova_tv, "uid": u_dict["id"]},
                )
                usuario_revogado = True

            cred_res = conn.execute(
                text("UPDATE credenciais_offline SET revogada = 1 WHERE colaborador_id = :colaborador_id AND revogada = 0"),
                {"colaborador_id": colaborador_id},
            )
            credenciais_revogadas = cred_res.rowcount or 0

            colab_row = conn.execute(
                text("SELECT email FROM colaboradores WHERE id = :colaborador_id"),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            convites_revogados = 0
            emails = set()
            if u_dict and u_dict.get("email"):
                emails.add(u_dict["email"].strip().lower())
            if colab_row and dict(colab_row).get("email"):
                emails.add(dict(colab_row)["email"].strip().lower())
            for em in emails:
                inv_res = conn.execute(
                    text("UPDATE convites_usuario SET revogado = 1 WHERE LOWER(email) = :email AND usado_em IS NULL AND revogado = 0"),
                    {"email": em},
                )
                convites_revogados += inv_res.rowcount or 0

            return {
                "usuario_revogado": usuario_revogado,
                "token_version": nova_tv,
                "credenciais_revogadas": credenciais_revogadas,
                "convites_revogados": convites_revogados,
            }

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

    def buscar_biometria_colaborador(self, colaborador_id: int) -> Optional[dict]:
        with self._session(write=False) as (conn, _):
            row = conn.execute(
                text("SELECT * FROM colaboradores_biometria_facial WHERE colaborador_id = :colaborador_id"),
                {"colaborador_id": colaborador_id},
            ).mappings().first()
            return dict(row) if row else None

    def salvar_biometria_colaborador(
        self,
        colaborador_id: int,
        embedding_vetor_json: str,
        foto_base64: str,
        termo_lgpd_id: Optional[int],
        usuario_id: Optional[int],
    ) -> dict:
        with self._session(write=True) as (conn, _):
            now_iso = datetime.now().isoformat()
            existente = conn.execute(
                text("SELECT id FROM colaboradores_biometria_facial WHERE colaborador_id = :colaborador_id"),
                {"colaborador_id": colaborador_id},
            ).first()
            if existente:
                conn.execute(
                    text("""
                        UPDATE colaboradores_biometria_facial
                        SET embedding_vetor = :embedding_vetor, foto_referencia_base64 = :foto_base64,
                            termo_consentimento_lgpd_id = :termo_lgpd_id, atualizado_em = :atualizado_em,
                            atualizado_por_usuario_id = :usuario_id
                        WHERE colaborador_id = :colaborador_id
                    """),
                    {
                        "embedding_vetor": embedding_vetor_json,
                        "foto_base64": foto_base64,
                        "termo_lgpd_id": termo_lgpd_id,
                        "atualizado_em": now_iso,
                        "usuario_id": usuario_id,
                        "colaborador_id": colaborador_id,
                    },
                )
            else:
                conn.execute(
                    text("""
                        INSERT INTO colaboradores_biometria_facial (
                            colaborador_id, embedding_vetor, foto_referencia_base64,
                            score_qualidade_cadastro, termo_consentimento_lgpd_id,
                            atualizado_em, atualizado_por_usuario_id
                        ) VALUES (
                            :colaborador_id, :embedding_vetor, :foto_base64,
                            1.0, :termo_lgpd_id, :atualizado_em, :usuario_id
                        )
                    """),
                    {
                        "colaborador_id": colaborador_id,
                        "embedding_vetor": embedding_vetor_json,
                        "foto_base64": foto_base64,
                        "termo_lgpd_id": termo_lgpd_id,
                        "atualizado_em": now_iso,
                        "usuario_id": usuario_id,
                    },
                )
            return {"sucesso": True, "atualizado_em": now_iso}

    def listar_biometrias_ativas(self) -> List[dict]:
        with self._session(write=False) as (conn, _):
            rows = conn.execute(
                text("""
                    SELECT b.id, b.colaborador_id, b.embedding_vetor, c.nome, c.cpf, c.matricula, c.status_contratual, c.empresa_id
                    FROM colaboradores_biometria_facial b
                    INNER JOIN colaboradores c ON c.id = b.colaborador_id
                    WHERE LOWER(c.status_contratual) = 'ativo'
                """)
            ).mappings().all()
            return [dict(r) for r in rows]

    def atualizar_pin_ponto(self, colaborador_id: int, pin_hash: str) -> None:
        with self._session(write=True) as (conn, _):
            conn.execute(
                text("UPDATE colaboradores SET pin_ponto_hash = :pin_hash WHERE id = :colaborador_id"),
                {"pin_hash": pin_hash, "colaborador_id": colaborador_id},
            )
