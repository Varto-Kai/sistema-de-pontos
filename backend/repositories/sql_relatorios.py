"""Repositório SQL para Hub de Relatórios Gerenciais do DP (FEAT-11 / TASK-126)."""
from typing import List, Optional
from ..core.ports import RelatoriosRepositoryPort
from ..database import get_connection
from .shared_queries import listar_liderados_gestor_sql


class SqlRelatoriosRepository(RelatoriosRepositoryPort):
    def obter_escopo_colaboradores(
        self,
        user: dict,
        unidade_id: Optional[int] = None,
        setor_id: Optional[int] = None,
    ) -> List[dict]:
        conn = get_connection()
        try:
            c = conn.cursor()
            role = user.get("role", "colaborador")
            colab_id = user.get("colaborador_id")

            if role in ("admin", "rh"):
                c.execute("""
                    SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                           nome, cpf, matricula, cargo, departamento
                    FROM colaboradores
                    ORDER BY nome;
                """)
                todos = [dict(r) for r in c.fetchall()]
            elif role == "gestor" and colab_id:
                liderados = listar_liderados_gestor_sql(conn, "gestor", int(colab_id))
                permitidos_ids = {item["id"] for item in liderados}
                permitidos_ids.add(int(colab_id))

                ph = ", ".join(["?"] * len(permitidos_ids))
                c.execute(f"""
                    SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                           nome, cpf, matricula, cargo, departamento
                    FROM colaboradores
                    WHERE id IN ({ph})
                    ORDER BY nome;
                """, list(permitidos_ids))
                todos = [dict(r) for r in c.fetchall()]
            elif colab_id:
                c.execute("""
                    SELECT id, empresa_id, unidade_id, setor_id, equipe_id, gestor_id,
                           nome, cpf, matricula, cargo, departamento
                    FROM colaboradores
                    WHERE id = ?;
                """, (int(colab_id),))
                todos = [dict(r) for r in c.fetchall()]
            else:
                todos = []

            filtrados = []
            for colab in todos:
                if unidade_id is not None and colab.get("unidade_id") is not None and int(colab["unidade_id"]) != int(unidade_id):
                    continue
                if setor_id is not None and colab.get("setor_id") is not None and int(colab["setor_id"]) != int(setor_id):
                    continue
                filtrados.append(colab)

            return filtrados
        finally:
            conn.close()

    def obter_totais_espelho(self, colaborador_id: int, competencia: str) -> dict:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("""
                SELECT COUNT(*) as total_batidas
                FROM marcacoes
                WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?;
            """, (colaborador_id, f"{competencia}%"))
            r_bat = c.fetchone()
            total_batidas = r_bat["total_batidas"] if r_bat else 0

            c.execute("""
                SELECT COUNT(*) as abonos
                FROM ajustes
                WHERE colaborador_id = ? AND data_ajuste LIKE ? AND status = 'APROVADO';
            """, (colaborador_id, f"{competencia}%"))
            r_ab = c.fetchone()
            total_abonos = r_ab["abonos"] if r_ab else 0

            return {"total_batidas": total_batidas, "total_abonos": total_abonos}
        finally:
            conn.close()

    def obter_dados_desvios(self, colaboradores_ids: List[int], competencia: str) -> List[dict]:
        if not colaboradores_ids:
            return []
        conn = get_connection()
        try:
            c = conn.cursor()
            ph = ", ".join(["?"] * len(colaboradores_ids))
            c.execute(f"""
                SELECT a.id, a.colaborador_id, a.data_ajuste, a.tipo_ajuste, a.justificativa, a.status,
                       c.nome, c.matricula, c.departamento
                FROM ajustes a
                JOIN colaboradores c ON a.colaborador_id = c.id
                WHERE a.colaborador_id IN ({ph}) AND a.data_ajuste LIKE ?
                ORDER BY a.data_ajuste DESC;
            """, colaboradores_ids + [f"{competencia}%"])
            return [dict(r) for r in c.fetchall()]
        finally:
            conn.close()

    def obter_dados_absenteismo(self, colaborador_id: int, competencia: str) -> dict:
        conn = get_connection()
        try:
            c = conn.cursor()
            c.execute("""
                SELECT COUNT(*) as total_atestados, COALESCE(SUM(d.horas_abono), 0) as horas_abonadas
                FROM detalhes_atestado d
                JOIN ajustes a ON d.ajuste_id = a.id
                WHERE a.colaborador_id = ? AND a.data_ajuste LIKE ? AND a.status = 'APROVADO';
            """, (colaborador_id, f"{competencia}%"))
            r_atest = c.fetchone()
            total_atestados = r_atest["total_atestados"] if r_atest else 0
            horas_abonadas = r_atest["horas_abonadas"] if r_atest else 0
            return {"total_atestados": total_atestados, "horas_abonadas": horas_abonadas}
        finally:
            conn.close()
