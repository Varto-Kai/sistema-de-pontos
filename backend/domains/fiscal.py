from datetime import date, timedelta
from typing import Optional
from fastapi import HTTPException, Request, Response
from pydantic import BaseModel

from ..database import get_connection
from ..portaria671 import Portaria671AFD
from ..calculation_engine import CalculationEngine
from ..security import SecurityEngine
from .identidade import registrar_auditoria_lgpd
from .clt import apurar_tratamento_mensal


# ==========================================
# Contratos de Entrada — Domínio 4 (Fiscal & Folha)
# ==========================================
class ExportarFolhaRequest(BaseModel):
    empresa_id: int = 1
    mes_ano: str
    previa: bool = False


def verificar_integridade_fiscal_dominio() -> dict:
    conn = get_connection()
    try:
        return Portaria671AFD.verificar_integridade_cadeia(conn)
    finally:
        conn.close()


def gerar_afd_fiscal_dominio(
    request: Request,
    data_inicio: Optional[str],
    data_fim: Optional[str],
    user: dict
) -> Response:
    """
    Método único para geração do AFD Portaria 671 (elimina duplicação entre /api/fiscal/afd e /api/export/afd).
    """
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM empresas LIMIT 1")
        empresa_row = c.fetchone()
        empresa = dict(empresa_row) if empresa_row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}

        query = "SELECT * FROM marcacoes WHERE 1=1"
        params = []
        if data_inicio:
            query += " AND substr(data_hora_marcacao, 1, 10) >= ?"
            params.append(data_inicio)
        if data_fim:
            query += " AND substr(data_hora_marcacao, 1, 10) <= ?"
            params.append(data_fim)
        query += " ORDER BY nsr ASC"

        c.execute(query, params)
        marcacoes = [dict(r) for r in c.fetchall()]

        client_ip = request.client.host if request.client else "127.0.0.1"
        registrar_auditoria_lgpd(
            conn=conn,
            usuario_id=user.get("id"),
            acao="EXPORTACAO_FISCAL",
            tipo_recurso="EXPORTACAO_FISCAL_AFD",
            recurso_id=f"{data_inicio or 'INICIO'}..{data_fim or 'FIM'}",
            detalhes=f"Exportação AFD Portaria 671 ({len(marcacoes)} registros)",
            ip_origem=client_ip
        )
    finally:
        conn.close()

    conteudo_afd = Portaria671AFD.gerar_afd_completo(empresa, marcacoes, data_inicio=data_inicio, data_fim=data_fim)
    return Response(
        content=conteudo_afd,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=AFD_Portaria671_{empresa.get('cnpj', '')}.txt"}
    )


def _obter_intervalo_mes(mes_ano: str) -> tuple[str, str]:
    ano, mes = map(int, mes_ano.split("-"))
    if mes == 12:
        ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
    else:
        ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day
    return f"{mes_ano}-01", f"{mes_ano}-{ultimo_dia:02d}"


def gerar_aej_fiscal_dominio(
    request: Request,
    mes_ano: Optional[str],
    data_inicio: Optional[str],
    data_fim: Optional[str],
    colaborador_id: Optional[int],
    user: dict
) -> dict:
    if mes_ano:
        dt_inicio, dt_fim = _obter_intervalo_mes(mes_ano)
    elif data_inicio and data_fim:
        dt_inicio = data_inicio
        dt_fim = data_fim
        mes_ano = dt_inicio[:7]
    else:
        mes_ano = date.today().strftime("%Y-%m")
        dt_inicio, dt_fim = _obter_intervalo_mes(mes_ano)

    periodo = {
        "mes_ano": mes_ano,
        "data_inicio": dt_inicio,
        "data_fim": dt_fim
    }

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM empresas LIMIT 1")
        empresa_row = c.fetchone()
        empresa = dict(empresa_row) if empresa_row else {"cnpj": "00000000000000", "razao_social": "EMPRESA EXEMPLO"}

        if colaborador_id:
            c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        elif user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores ORDER BY id ASC")
        else:
            c.execute(
                "SELECT * FROM colaboradores WHERE gestor_id = ? OR id = ? ORDER BY id ASC",
                (user["colaborador_id"], user["colaborador_id"])
            )

        colaboradores = [dict(r) for r in c.fetchall()]
        colaboradores_detalhes = []

        for colab in colaboradores:
            cid = colab["id"]
            horario_contratual = {
                "escala_tipo": colab.get("escala_tipo", "5x2"),
                "jornada_diaria_minutos": colab.get("jornada_diaria_minutos", 480),
                "horario_entrada": colab.get("horario_entrada", "08:00"),
                "horario_saida_intervalo": colab.get("horario_saida_intervalo", "12:00"),
                "horario_retorno_intervalo": colab.get("horario_retorno_intervalo", "13:00"),
                "horario_saida": colab.get("horario_saida", "17:00")
            }

            c.execute("""
            SELECT nsr, data_hora_marcacao, tipo_coletor, indicador_conexao, hash_sha256
            FROM marcacoes
            WHERE colaborador_id = ? AND substr(data_hora_marcacao, 1, 10) >= ? AND substr(data_hora_marcacao, 1, 10) <= ?
            ORDER BY nsr ASC
            """, (cid, dt_inicio, dt_fim))
            marcacoes_rep_p = [dict(r) for r in c.fetchall()]

            c.execute("""
            SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, aprovado_por, status, data_aprovacao
            FROM ajustes
            WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste = 'INCLUSAO_PONTO'
            ORDER BY data_ajuste ASC, hora_ajuste ASC
            """, (cid, dt_inicio, dt_fim))
            marcacoes_incluidas_ptrp = [
                {
                    "id": aj["id"],
                    "tipo": "INCLUSAO_GESTOR",
                    "tipo_ajuste": aj["tipo_ajuste"],
                    "data_ajuste": aj["data_ajuste"],
                    "hora_ajuste": aj["hora_ajuste"],
                    "autor": aj["aprovado_por"] or "Gestor Responsável",
                    "justificativa": aj["justificativa"],
                    "status": aj["status"],
                    "data_aprovacao": aj["data_aprovacao"]
                }
                for aj in c.fetchall()
            ]

            c.execute("""
            SELECT id, tipo_ajuste, data_ajuste, hora_ajuste, justificativa, motivo_legal, anexo_nome, aprovado_por, status, data_aprovacao
            FROM ajustes
            WHERE colaborador_id = ? AND data_ajuste >= ? AND data_ajuste <= ? AND tipo_ajuste != 'INCLUSAO_PONTO'
            ORDER BY data_ajuste ASC
            """, (cid, dt_inicio, dt_fim))
            ausencias_abonos = [
                {
                    "id": aj["id"],
                    "tipo_ajuste": aj["tipo_ajuste"],
                    "data_ajuste": aj["data_ajuste"],
                    "hora_ajuste": aj["hora_ajuste"] or "00:00",
                    "motivo_legal": aj["motivo_legal"],
                    "justificativa": aj["justificativa"],
                    "anexo_nome": aj["anexo_nome"],
                    "status": aj["status"],
                    "autor": aj["aprovado_por"] or "Gestor Responsável",
                    "data_aprovacao": aj["data_aprovacao"]
                }
                for aj in c.fetchall()
            ]

            try:
                tratamento = apurar_tratamento_mensal(cid, mes_ano, user)
                totais = tratamento["totais"]
            except Exception:
                totais = {
                    "trabalhado_minutos": 0,
                    "previsto_minutos": 0,
                    "he_50_minutos": 0,
                    "he_100_minutos": 0,
                    "noturno_minutos": 0,
                    "atraso_minutos": 0,
                    "faltas_dias": 0,
                    "saldo_banco_minutos": 0
                }

            colaboradores_detalhes.append({
                "id": colab["id"],
                "nome": colab["nome"],
                "cpf": colab["cpf"],
                "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
                "matricula": colab["matricula"],
                "cargo": colab["cargo"],
                "departamento": colab["departamento"],
                "horario_contratual": horario_contratual,
                "marcacoes_rep_p": marcacoes_rep_p,
                "marcacoes_incluidas_ptrp": marcacoes_incluidas_ptrp,
                "ausencias_abonos": ausencias_abonos,
                "totais_apurados": totais
            })

        client_ip = request.client.host if request.client else "127.0.0.1"
        registrar_auditoria_lgpd(
            conn=conn,
            usuario_id=user.get("id"),
            acao="EXPORTACAO_FISCAL",
            tipo_recurso="EXPORTACAO_FISCAL_AEJ",
            recurso_id=mes_ano,
            detalhes=f"Exportação AEJ Portaria 671 para competência {mes_ano}",
            ip_origem=client_ip
        )
    finally:
        conn.close()

    return Portaria671AFD.gerar_estrutura_aej(empresa, colaboradores_detalhes, periodo)


def executar_exportacao_folha_dominio(
    empresa_id: int,
    mes_ano: str,
    previa: bool,
    request: Request,
    user: dict
) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM competencias WHERE mes_ano = ?", (mes_ano,))
        comp = c.fetchone()
        esta_fechada = bool(comp and comp["status"] == "FECHADO")
        versao_comp = comp["versao_atual"] if comp else 1

        if not esta_fechada and not previa:
            raise HTTPException(
                status_code=400,
                detail="Competência aberta. Exportações oficiais só são permitidas para competências fechadas. Utilize previa=true para simulação."
            )

        c.execute("SELECT * FROM empresas WHERE id = ?", (empresa_id,))
        emp_row = c.fetchone()
        if not emp_row:
            c.execute("SELECT * FROM empresas LIMIT 1")
            emp_row = c.fetchone()
        empresa = dict(emp_row) if emp_row else {"id": empresa_id, "razao_social": "EMPRESA PADRÃO", "cnpj": "00.000.000/0001-00"}

        c.execute("SELECT * FROM rubricas_folha WHERE empresa_id = ?", (empresa["id"],))
        rubricas_map = {r["tipo_evento"]: dict(r) for r in c.fetchall()}

        if user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores WHERE empresa_id = ? ORDER BY nome ASC", (empresa["id"],))
        else:
            c.execute(
                "SELECT * FROM colaboradores WHERE empresa_id = ? AND (gestor_id = ? OR id = ?) ORDER BY nome ASC",
                (empresa["id"], user.get("colaborador_id"), user.get("colaborador_id"))
            )
        colaboradores = [dict(r) for r in c.fetchall()]

        eventos_exportados = []
        eventos_sem_rubrica = set()

        for colab in colaboradores:
            tratamento = apurar_tratamento_mensal(colab["id"], mes_ano, user)
            tot = tratamento["totais"]

            mapa_valores = [
                ("HORAS_NORMAIS", tot["trabalhado_minutos"]),
                ("HORAS_EXTRAS_50", tot["he_50_minutos"]),
                ("HORAS_EXTRAS_100", tot["he_100_minutos"]),
                ("ADICIONAL_NOTURNO", tot["noturno_minutos"]),
                ("ATRASOS", tot["atraso_minutos"]),
                ("FALTAS", tot["faltas_dias"] * (colab.get("jornada_diaria_minutos") or 480)),
                ("BANCO_HORAS", abs(tot["saldo_banco_minutos"]))
            ]

            for tipo_ev, val_min in mapa_valores:
                if val_min > 0:
                    if tipo_ev not in rubricas_map:
                        eventos_sem_rubrica.add(tipo_ev)
                    else:
                        rub = rubricas_map[tipo_ev]
                        eventos_exportados.append({
                            "colaborador_id": colab["id"],
                            "matricula": colab["matricula"],
                            "colaborador_nome": colab["nome"],
                            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
                            "tipo_evento": tipo_ev,
                            "codigo_rubrica": rub["codigo_rubrica"],
                            "descricao_rubrica": rub["descricao"],
                            "valor_minutos": val_min,
                            "horas_formatadas": CalculationEngine.formatar_minutos_para_hhmm(val_min),
                            "horas_decimais": round(val_min / 60.0, 2)
                        })

        if eventos_sem_rubrica:
            faltantes_str = ", ".join(sorted(eventos_sem_rubrica))
            raise HTTPException(
                status_code=422,
                detail=f"Eventos sem rubrica configurada: {faltantes_str}. Cadastre as rubricas antes de exportar."
            )

        client_ip = request.client.host if request.client else "127.0.0.1"
        registrar_auditoria_lgpd(
            conn=conn,
            usuario_id=user.get("id"),
            acao="EXPORTACAO_FOLHA",
            tipo_recurso="EXPORTACAO_FOLHA_PAGAMENTO",
            recurso_id=mes_ano,
            detalhes=f"Exportação de folha {'PRÉVIA' if previa or not esta_fechada else 'OFICIAL'} da competência {mes_ano} ({len(eventos_exportados)} eventos)",
            ip_origem=client_ip
        )

        oficial = bool(esta_fechada and not previa)
        return {
            "oficial": oficial,
            "aviso": None if oficial else "PRÉVIA PROVISÓRIA - COMPETÊNCIA ABERTA OU SIMULAÇÃO NÃO OFICIAL",
            "competencia": mes_ano,
            "versao": versao_comp,
            "empresa": {
                "id": empresa["id"],
                "razao_social": empresa["razao_social"],
                "cnpj": empresa["cnpj"]
            },
            "quantidade_eventos": len(eventos_exportados),
            "eventos": eventos_exportados
        }
    finally:
        conn.close()


def exportar_folha_legado_dominio(mes_ano: str, user: dict) -> dict:
    conn = get_connection()
    try:
        c = conn.cursor()
        if user["role"] == "admin":
            c.execute("SELECT * FROM colaboradores ORDER BY nome")
        else:
            c.execute("SELECT * FROM colaboradores WHERE gestor_id = ? ORDER BY nome", (user["colaborador_id"],))
        colaboradores = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    linhas_folha = []
    for colab in colaboradores:
        tratamento = apurar_tratamento_mensal(colab["id"], mes_ano, user)
        tot = tratamento["totais"]

        linhas_folha.append({
            "matricula": colab["matricula"],
            "colaborador": colab["nome"],
            "cpf_mascarado": SecurityEngine.mask_cpf(colab["cpf"]),
            "competencia": mes_ano,
            "rubricas": [
                {"codigo": "001", "descricao": "Horas Normais Trabalhadas", "horas": tot["trabalhado_formatado"], "minutos": tot["trabalhado_minutos"]},
                {"codigo": "050", "descricao": "Horas Extras 50%", "horas": tot["he_50_formatado"], "minutos": tot["he_50_minutos"]},
                {"codigo": "100", "descricao": "Horas Extras 100% (Domingo/Feriado)", "horas": tot["he_100_formatado"], "minutos": tot["he_100_minutos"]},
                {"codigo": "200", "descricao": "Adicional Noturno (com hora ficta)", "horas": tot["noturno_formatado"], "minutos": tot["noturno_minutos"]},
                {"codigo": "301", "descricao": "Desconto de Atrasos / Saídas Antecipadas", "horas": tot["atraso_formatado"], "minutos": tot["atraso_minutos"]},
                {"codigo": "302", "descricao": "Desconto de Faltas Integrais", "horas": f"{tot['faltas_dias'] * 8}:00", "minutos": tot["faltas_dias"] * 480},
                {"codigo": "400", "descricao": "Crédito/Débito Banco de Horas", "horas": tot["saldo_banco_formatado"], "minutos": tot["saldo_banco_minutos"]}
            ]
        })

    return {
        "competencia": mes_ano,
        "formato": "Layout Padrão Integração Folha / eSocial",
        "quantidade_colaboradores": len(linhas_folha),
        "registros": linhas_folha
    }

