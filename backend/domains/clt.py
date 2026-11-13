"""
Domínio 2 — Motor Trabalhista CLT & Apuração Mensal (Camada Use Cases & Entities).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de `CltRepositoryPort`, `CalculationEngine` e `SecurityEngine`.
"""
from datetime import date, timedelta, datetime

from ..core.exceptions import ForbiddenError, ResourceNotFoundError
from ..core.ports import CltRepositoryPort
from ..calculation_engine import CalculationEngine
from ..security import SecurityEngine


class ApurarTratamentoMensalUseCase:
    """Caso de Uso explícito para Apuração Mensal CLT com Inversão de Dependência (DIP)."""

    def __init__(self, repo: CltRepositoryPort):
        self.repo = repo

    def execute(self, colaborador_id: int, mes_ano: str, user: dict) -> dict:
        return apurar_tratamento_mensal(
            colaborador_id=colaborador_id,
            mes_ano=mes_ano,
            user=user,
            repo=self.repo
        )


def apurar_tratamento_mensal(
    colaborador_id: int,
    mes_ano: str,
    user: dict,
    repo: CltRepositoryPort
) -> dict:
    """
    Orquestra a apuração mensal de jornada de um colaborador delegando integralmente
    as regras matemáticas/trabalhistas ao `CalculationEngine.apurar_periodo`.
    """
    if user["role"] == "colaborador" and user.get("colaborador_id") != colaborador_id:
        raise ForbiddenError("Acesso negado: Você só pode visualizar o seu próprio espelho de ponto.")

    colab = repo.buscar_colaborador_por_id(colaborador_id)
    if not colab:
        raise ResourceNotFoundError("Colaborador não encontrado")

    if (
        user["role"] == "gestor"
        and colab.get("gestor_id") != user.get("colaborador_id")
        and colab["id"] != user.get("colaborador_id")
    ):
        raise ForbiddenError("Acesso negado: Este colaborador não pertence à sua equipe.")

    ano, mes = map(int, mes_ano.split("-"))
    hoje = date.today()
    if hoje.year == ano and hoje.month == mes:
        ultimo_dia = hoje.day
    else:
        if mes == 12:
            ultimo_dia = (date(ano + 1, 1, 1) - timedelta(days=1)).day
        else:
            ultimo_dia = (date(ano, mes + 1, 1) - timedelta(days=1)).day

    marcacoes = repo.listar_marcacoes_periodo(colaborador_id=colaborador_id, mes_ano=mes_ano)
    ajustes = repo.listar_ajustes_periodo(colaborador_id=colaborador_id, mes_ano=mes_ano)
    afastamentos_datas = (
        repo.listar_datas_afastamento_periodo(colaborador_id=colaborador_id, mes_ano=mes_ano)
        if hasattr(repo, "listar_datas_afastamento_periodo")
        else {}
    )

    # Sanitização LGPD de Ajustes médicos (sigilo de CID para gestores)
    if user["role"] == "gestor" and colaborador_id != user.get("colaborador_id"):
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

    dias_enriquecidos = []
    DIAS_SEMANA = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]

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

        dt_obj = datetime.strptime(apurado["data"], "%Y-%m-%d")
        dia_semana_str = DIAS_SEMANA[dt_obj.weekday()]
        eh_dia_util = apurado["total_previsto_minutos"] > 0
        batidas = apurado.get("batidas", [])
        batida_em_afastamento = bool(batidas) and (apurado["data"] in afastamentos_datas)
        alerta_auditoria = "BatidaEmPeriodoDeAfastamento" if batida_em_afastamento else None
        ocorrencias_dia = list(apurado.get("ocorrencias") or [])
        if batida_em_afastamento and alerta_auditoria not in ocorrencias_dia:
            ocorrencias_dia.append(
                f"Batida durante {afastamentos_datas[apurado['data']].lower()} homologado (Portaria 671 — coleta livre)"
            )

        dias_enriquecidos.append({
            **apurado,
            "dia_semana": dia_semana_str,
            "eh_dia_util": eh_dia_util,
            "marcacoes": batidas,
            "ocorrencias": ocorrencias_dia,
            "alerta_auditoria": alerta_auditoria,
            "motivo_afastamento_batida": afastamentos_datas.get(apurado["data"]) if batida_em_afastamento else None,
            "total_trabalhado_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["total_trabalhado_minutos"]),
            "total_previsto_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["total_previsto_minutos"]),
            "saldo_banco_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["saldo_banco_minutos"]),
            "horas_extras_50_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["horas_extras_50_minutos"]),
            "horas_extras_100_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["horas_extras_100_minutos"]),
            "adicional_noturno_formatado": CalculationEngine.formatar_minutos_para_hhmm(apurado["adicional_noturno_minutos"]),
        })

    espelho_row = repo.buscar_espelho_mensal(colaborador_id=colaborador_id, mes_ano=mes_ano)
    assinado = bool(espelho_row["assinado_colaborador"]) if espelho_row else False
    dt_assinatura = espelho_row.get("data_assinatura") if espelho_row else None
    versao_espelho = espelho_row.get("versao", 1) if espelho_row else 1
    hash_espelho = espelho_row.get("hash_integridade_espelho") if espelho_row else None
    ip_espelho = espelho_row.get("ip_assinatura") if espelho_row else None
    assinado_gestor = bool(espelho_row.get("assinado_gestor")) if espelho_row else False
    dt_assinatura_gestor = espelho_row.get("data_assinatura_gestor") if espelho_row else None
    hash_contra = espelho_row.get("hash_contra_assinatura") if espelho_row else None
    status_assinatura = (
        espelho_row.get("status_assinatura")
        if espelho_row
        else "AGUARDANDO_COLABORADOR"
    )
    motivo_contestacao = espelho_row.get("motivo_contestacao") if espelho_row else None
    versoes_historico = espelho_row.get("versoes", []) if espelho_row else []

    colab_dict = dict(colab)
    colab_dict["cpf_mascarado"] = SecurityEngine.mask_cpf(colab_dict["cpf"])
    del colab_dict["cpf"]

    return {
        "colaborador": colab_dict,
        "mes_ano": mes_ano,
        "versao": versao_espelho,
        "assinado": assinado,
        "data_assinatura": dt_assinatura,
        "hash_integridade": hash_espelho,
        "ip_assinatura": ip_espelho,
        "assinado_gestor": assinado_gestor,
        "data_assinatura_gestor": dt_assinatura_gestor,
        "hash_contra_assinatura": hash_contra,
        "status_assinatura": status_assinatura,
        "motivo_contestacao": motivo_contestacao,
        "versoes": versoes_historico,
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
        "dias": dias_enriquecidos
    }
