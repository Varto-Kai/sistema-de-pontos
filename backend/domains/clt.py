from datetime import date, timedelta
from fastapi import HTTPException

from ..database import get_connection
from ..calculation_engine import CalculationEngine
from ..security import SecurityEngine


# ==========================================
# Domínio 2 — Motor Trabalhista CLT & Apuração Mensal
# ==========================================
def apurar_tratamento_mensal(colaborador_id: int, mes_ano: str, user: dict) -> dict:
    """
    Orquestra a apuração mensal de jornada de um colaborador delegando integralmente
    as regras matemáticas/trabalhistas ao CalculationEngine.apurar_periodo.
    """
    if user["role"] == "colaborador" and user["colaborador_id"] != colaborador_id:
        raise HTTPException(status_code=403, detail="Acesso negado: Você só pode visualizar o seu próprio espelho de ponto.")

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM colaboradores WHERE id = ?", (colaborador_id,))
        colab = c.fetchone()
        if not colab:
            raise HTTPException(status_code=404, detail="Colaborador não encontrado")

        if user["role"] == "gestor" and colab["gestor_id"] != user["colaborador_id"] and colab["id"] != user["colaborador_id"]:
            raise HTTPException(status_code=403, detail="Acesso negado: Este colaborador não pertence à sua equipe.")

        ano, mes = map(int, mes_ano.split("-"))
        hoje = date.today()
        if hoje.year == ano and hoje.month == mes:
            ultimo_dia = hoje.day
        else:
            if mes == 12:
                ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
            else:
                ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day

        c.execute("""
        SELECT * FROM marcacoes 
        WHERE colaborador_id = ? AND data_hora_marcacao LIKE ?
        ORDER BY data_hora_marcacao ASC
        """, (colaborador_id, f"{mes_ano}%"))
        marcacoes = [dict(r) for r in c.fetchall()]

        c.execute("""
        SELECT * FROM ajustes 
        WHERE colaborador_id = ? AND data_ajuste LIKE ?
        """, (colaborador_id, f"{mes_ano}%"))
        ajustes = [dict(r) for r in c.fetchall()]

        # Sanitização LGPD de Ajustes médicos (sigilo de CID para gestores)
        if user["role"] == "gestor" and colaborador_id != user["colaborador_id"]:
            for aj in ajustes:
                if aj.get("tipo_ajuste") == "ABONO_ATESTADO":
                    aj["motivo_legal"] = "Sigilo Médico / Atestado Homologado (LGPD Art. 11)"
                    aj["anexo_nome"] = "[Documento Médico Restrito]"

        dt_inicio_mes = f"{ano:04d}-{mes:02d}-01"
        dt_fim_mes = f"{ano:04d}-{mes:02d}-{ultimo_dia:02d}"
        dias_apurados = CalculationEngine.apurar_periodo(
            colaborador=dict(colab),
            data_inicio=dt_inicio_mes,
            data_fim=dt_fim_mes,
            marcacoes=marcacoes,
            ajustes=ajustes
        )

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

        for apurado in dias_apurados:
            totais["trabalhado_minutos"] += apurado["total_trabalhado_minutos"]
            totais["previsto_minutos"] += apurado["total_previsto_minutos"]
            totais["he_50_minutos"] += apurado["horas_extras_50_minutos"]
            totais["he_100_minutos"] += apurado["horas_extras_100_minutos"]
            totais["noturno_minutos"] += apurado["adicional_noturno_minutos"]
            totais["atraso_minutos"] += apurado["atrasos_minutos"]
            totais["saldo_banco_minutos"] += apurado["saldo_banco_minutos"]
            if apurado["eh_falta"]:
                totais["faltas_dias"] += 1

        c.execute("""
        SELECT assinado_colaborador, data_assinatura, ip_assinatura, hash_integridade_espelho, versao, status 
        FROM espelho_mensal 
        WHERE colaborador_id = ? AND mes_ano = ?
        ORDER BY versao DESC LIMIT 1
        """, (colaborador_id, mes_ano))
        espelho_row = c.fetchone()
        assinado = bool(espelho_row["assinado_colaborador"]) if espelho_row else False
        dt_assinatura = espelho_row["data_assinatura"] if espelho_row else None
        versao_espelho = espelho_row["versao"] if espelho_row else 1
        hash_espelho = espelho_row["hash_integridade_espelho"] if espelho_row else None
        ip_espelho = espelho_row["ip_assinatura"] if espelho_row else None

        colab_dict = dict(colab)
        colab_dict["cpf_mascarado"] = SecurityEngine.mask_cpf(colab_dict["cpf"])
        del colab_dict["cpf"]
    finally:
        conn.close()

    return {
        "colaborador": colab_dict,
        "mes_ano": mes_ano,
        "versao": versao_espelho,
        "assinado": assinado,
        "data_assinatura": dt_assinatura,
        "hash_integridade": hash_espelho,
        "ip_assinatura": ip_espelho,
        "totais": {
            **totais,
            "trabalhado_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["trabalhado_minutos"]),
            "previsto_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["previsto_minutos"]),
            "he_50_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["he_50_minutos"]),
            "he_100_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["he_100_minutos"]),
            "noturno_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["noturno_minutos"]),
            "atraso_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["atraso_minutos"]),
            "saldo_banco_formatado": CalculationEngine.formatar_minutos_para_hhmm(totais["saldo_banco_minutos"])
        },
        "dias": dias_apurados
    }

