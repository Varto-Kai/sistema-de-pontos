"""Implementação SQL concreta de `ColaboradoresRepositoryPort` (Sprint 1 — TASK-088)."""
from datetime import datetime
from typing import List, Optional

from .base import SqlRepositoryBase
from .shared_queries import registrar_auditoria_lgpd_sql, buscar_colaborador_por_id_sql


class SqlColaboradoresRepository(SqlRepositoryBase):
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

    def listar_colaboradores_filtrados(
        self,
        role: str,
        usuario_colaborador_id: Optional[int],
        status: Optional[str] = None,
        departamento: Optional[str] = None,
        busca: Optional[str] = None,
    ) -> List[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            clauses: List[str] = []
            params: List[object] = []

            if role == "colaborador":
                clauses.append("c.id = ?")
                params.append(usuario_colaborador_id or -1)
            elif role == "gestor":
                clauses.append("(c.gestor_id = ? OR c.id = ?)")
                cid = usuario_colaborador_id or -1
                params.extend([cid, cid])

            if status and status.upper() != "TODOS":
                clauses.append("COALESCE(c.status_contratual, 'ATIVO') = ?")
                params.append(status.upper())

            if departamento and departamento.upper() != "TODOS":
                clauses.append("LOWER(c.departamento) = LOWER(?)")
                params.append(departamento.strip())

            if busca and busca.strip():
                like = f"%{busca.strip().lower()}%"
                digits = "".join(ch for ch in busca if ch.isdigit())
                if digits:
                    clauses.append(
                        "(LOWER(c.nome) LIKE ? OR LOWER(COALESCE(c.matricula, '')) LIKE ? OR c.cpf LIKE ? OR LOWER(COALESCE(c.email, '')) LIKE ?)"
                    )
                    params.extend([like, like, f"%{digits}%", like])
                else:
                    clauses.append(
                        "(LOWER(c.nome) LIKE ? OR LOWER(COALESCE(c.matricula, '')) LIKE ? OR LOWER(COALESCE(c.email, '')) LIKE ?)"
                    )
                    params.extend([like, like, like])

            where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            c.execute(
                f"""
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
                """,
                tuple(params),
            )
            return [dict(r) for r in c.fetchall()]
        finally:
            if _own:
                conn.close()

    def buscar_colaborador_detalhe(self, colaborador_id: int) -> Optional[dict]:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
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
                WHERE c.id = ?
                """,
                (colaborador_id,),
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if _own:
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

    def criar_colaborador(self, data: dict) -> int:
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
                    saldo_banco_minutos, isento_ponto, genero, regra_escala_dominical,
                    data_admissao, data_nascimento, telefone, status_contratual,
                    data_desligamento, salario_base, tipo_contrato
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["empresa_id"],
                    data.get("gestor_id"),
                    data["nome"],
                    data["cpf"],
                    data.get("pis"),
                    data["matricula"],
                    data.get("email"),
                    data["cargo"],
                    data["departamento"],
                    data.get("escala_tipo", "5x2"),
                    data.get("jornada_diaria_minutos", 480),
                    data.get("horario_entrada", "08:00"),
                    data.get("horario_saida_intervalo", "12:00"),
                    data.get("horario_retorno_intervalo", "13:00"),
                    data.get("horario_saida", "17:00"),
                    data.get("tolerancia_diaria_minutos", 10),
                    data.get("banco_horas_ativo", 1),
                    data.get("isento_ponto", 0),
                    data.get("genero"),
                    data.get("regra_escala_dominical", "AUTO"),
                    data.get("data_admissao"),
                    data.get("data_nascimento"),
                    data.get("telefone"),
                    data.get("status_contratual", "ATIVO"),
                    data.get("data_desligamento"),
                    data.get("salario_base"),
                    data.get("tipo_contrato", "CLT"),
                ),
            )
            colab_id = int(c.lastrowid or 0)
            from .sql_ferias import calcular_datas_periodo_aquisitivo

            pa_datas = calcular_datas_periodo_aquisitivo(
                data_admissao=data.get("data_admissao"),
                retroagir_se_ausente=False,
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
                    pa_datas["inicio_periodo"],
                    pa_datas["fim_periodo"],
                    pa_datas["dias_direito"],
                    pa_datas["data_limite_concessao"],
                    pa_datas["status"],
                ),
            )
            if _own:
                conn.commit()
            return colab_id
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()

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

        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            set_sql = ", ".join(f"{k} = ?" for k, _ in updates)
            params = [v for _, v in updates] + [colaborador_id]
            c.execute(f"UPDATE colaboradores SET {set_sql} WHERE id = ?", tuple(params))
            if _own:
                conn.commit()
        except Exception:
            if _own:
                conn.rollback()
            raise
        finally:
            if _own:
                conn.close()
        return self.buscar_colaborador_detalhe(colaborador_id)

    def alterar_status_colaborador(
        self, colaborador_id: int, novo_status: str, data_desligamento: Optional[str] = None
    ) -> None:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                UPDATE colaboradores
                SET status_contratual = ?,
                    data_desligamento = CASE WHEN ? = 'DESLIGADO' THEN ? ELSE NULL END
                WHERE id = ?
                """,
                (novo_status, novo_status, data_desligamento, colaborador_id),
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

    def revogar_acessos_colaborador(self, colaborador_id: int) -> dict:
        conn, _own = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute("SELECT id, email, ativo, token_version FROM usuarios WHERE colaborador_id = ?", (colaborador_id,))
            usuario_row = c.fetchone()
            usuario_revogado = False
            nova_tv = None
            if usuario_row:
                u_dict = dict(usuario_row)
                nova_tv = int(u_dict.get("token_version") or 1) + 1
                c.execute(
                    "UPDATE usuarios SET ativo = 0, token_version = ? WHERE id = ?",
                    (nova_tv, u_dict["id"]),
                )
                usuario_revogado = True

            c.execute(
                "UPDATE credenciais_offline SET revogada = 1 WHERE colaborador_id = ? AND revogada = 0",
                (colaborador_id,),
            )
            credenciais_revogadas = c.rowcount or 0

            c.execute("SELECT email FROM colaboradores WHERE id = ?", (colaborador_id,))
            colab_row = c.fetchone()
            convites_revogados = 0
            emails = set()
            if usuario_row and dict(usuario_row).get("email"):
                emails.add(dict(usuario_row)["email"].strip().lower())
            if colab_row and dict(colab_row).get("email"):
                emails.add(dict(colab_row)["email"].strip().lower())
            for em in emails:
                c.execute(
                    "UPDATE convites_usuario SET revogado = 1 WHERE LOWER(email) = ? AND usado_em IS NULL AND revogado = 0",
                    (em,),
                )
                convites_revogados += c.rowcount or 0

            if _own:

                conn.commit()
            return {
                "usuario_revogado": usuario_revogado,
                "token_version": nova_tv,
                "credenciais_revogadas": credenciais_revogadas,
                "convites_revogados": convites_revogados,
            }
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

    def buscar_biometria_colaborador(self, colaborador_id: int) -> Optional[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "SELECT * FROM colaboradores_biometria_facial WHERE colaborador_id = ?",
                (colaborador_id,)
            )
            row = c.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def salvar_biometria_colaborador(
        self,
        colaborador_id: int,
        embedding_vetor_json: str,
        foto_base64: str,
        termo_lgpd_id: Optional[int],
        usuario_id: Optional[int],
    ) -> dict:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            now_iso = datetime.now().isoformat()
            existente = self.buscar_biometria_colaborador(colaborador_id)
            if existente:
                c.execute(
                    """
                    UPDATE colaboradores_biometria_facial
                    SET embedding_vetor = ?, foto_referencia_base64 = ?,
                        termo_consentimento_lgpd_id = ?, atualizado_em = ?,
                        atualizado_por_usuario_id = ?
                    WHERE colaborador_id = ?
                    """,
                    (embedding_vetor_json, foto_base64, termo_lgpd_id, now_iso, usuario_id, colaborador_id)
                )
            else:
                c.execute(
                    """
                    INSERT INTO colaboradores_biometria_facial (
                        colaborador_id, embedding_vetor, foto_referencia_base64,
                        score_qualidade_cadastro, termo_consentimento_lgpd_id,
                        atualizado_em, atualizado_por_usuario_id
                    ) VALUES (?, ?, ?, 1.0, ?, ?, ?)
                    """,
                    (colaborador_id, embedding_vetor_json, foto_base64, termo_lgpd_id, now_iso, usuario_id)
                )
            if should_close:
                conn.commit()
            return {"sucesso": True, "atualizado_em": now_iso}
        except Exception:
            if should_close:
                conn.rollback()
            raise
        finally:
            if should_close:
                conn.close()

    def listar_biometrias_ativas(self) -> List[dict]:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                """
                SELECT b.id, b.colaborador_id, b.embedding_vetor, c.nome, c.cpf, c.matricula, c.status_contratual, c.empresa_id
                FROM colaboradores_biometria_facial b
                INNER JOIN colaboradores c ON c.id = b.colaborador_id
                WHERE LOWER(c.status_contratual) = 'ativo'
                """
            )
            rows = c.fetchall()
            return [dict(r) for r in rows]
        finally:
            if should_close:
                conn.close()

    def atualizar_pin_ponto(self, colaborador_id: int, pin_hash: str) -> None:
        conn, should_close = self._acquire_conn()
        try:
            c = conn.cursor()
            c.execute(
                "UPDATE colaboradores SET pin_ponto_hash = ? WHERE id = ?",
                (pin_hash, colaborador_id)
            )
            if should_close:
                conn.commit()
        except Exception:
            if should_close:
                conn.rollback()
            raise
        finally:
            if should_close:
                conn.close()
