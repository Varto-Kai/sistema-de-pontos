import pytest
from datetime import datetime, timedelta
from backend.calculation_engine import CalculationEngine

def test_cenario_3_1_tolerancia_dentro_do_limite():
    """
    Cenário 3.1: Tolerância dentro do limite (Art. 58 § 1º CLT e Súmula 366 TST)
    - Jornada prevista: 08:00 às 17:00 (480 min, com 1h intervalo).
    - Marcações: 08:04 e 17:02 (desvios de 4 e 2 min, soma 6 <= 10 min).
    - Apura jornada contratual exata de 480 minutos, sem atraso e sem hora extra.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horario_entrada": "08:00",
        "horario_saida": "17:00",
        "horario_saida_intervalo": "12:00",
        "horario_retorno_intervalo": "13:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-15T08:04:00-03:00",
        "2026-10-15T17:02:00-03:00"
    ]

    res = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes)

    assert res["total_previsto_minutos"] == 480
    assert res["total_trabalhado_minutos"] == 480, "Dentro da tolerância, deve apurar a jornada prevista exata"
    assert res["horas_extras_50_minutos"] == 0, "Não deve haver horas extras dentro da tolerância"
    assert res["atrasos_minutos"] == 0, "Não deve haver atrasos dentro da tolerância"
    assert res["eh_falta"] is False
    assert len(res["inconsistencias"]) == 0

def test_cenario_3_2_tolerancia_excedida_computo_integral():
    """
    Cenário 3.2: Tolerância excedida (conta o tempo inteiro)
    Caso A: Entrada 08:07 e saída 17:00 -> desvio de 7 min (> 5 min).
            Apura 7 minutos de atraso integralmente (e não apenas 2 minutos).
    Caso B: Entrada 08:05 e saída 16:54 -> desvios de 5 e 6 min.
            Saída antecipada excede 5 min (6 > 5 e soma 11 > 10).
            Apura 11 minutos de atraso integralmente.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horario_entrada": "08:00",
        "horario_saida": "17:00",
        "horario_saida_intervalo": "12:00",
        "horario_retorno_intervalo": "13:00",
        "banco_horas_ativo": 0
    }

    # Caso A: 08:07 e 17:00
    marcacoes_a = [
        "2026-10-15T08:07:00-03:00",
        "2026-10-15T17:00:00-03:00"
    ]
    res_a = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_a)
    assert res_a["atrasos_minutos"] == 7, "Desvio > 5 min deve computar os 7 minutos de atraso integralmente"
    assert res_a["total_trabalhado_minutos"] == 473
    assert res_a["horas_extras_50_minutos"] == 0

    # Caso B: 08:05 e 16:54
    marcacoes_b = [
        "2026-10-15T08:05:00-03:00",
        "2026-10-15T16:54:00-03:00"
    ]
    res_b = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_b)
    assert res_b["atrasos_minutos"] == 11, "Desvios somados (5 + 6 = 11 min) devem ser computados integralmente"
    assert res_b["total_trabalhado_minutos"] == 469
    assert res_b["horas_extras_50_minutos"] == 0

def test_cenario_3_2_tolerancia_excedida_horas_extras_integrais():
    """
    Cenário 3.2 complementar: Batida com hora extra excedendo 5 minutos
    - Entrada 08:00 e saída 17:08 (desvio de 8 min > 5 min)
    - Deve computar 8 minutos de hora extra integralmente (e não apenas 3 min).
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horario_entrada": "08:00",
        "horario_saida": "17:00",
        "horario_saida_intervalo": "12:00",
        "horario_retorno_intervalo": "13:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T17:08:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes)
    assert res["horas_extras_50_minutos"] == 8, "Desvio de 8 min deve apurar 8 min de hora extra integral"
    assert res["total_trabalhado_minutos"] == 488
    assert res["atrasos_minutos"] == 0

def test_cenario_3_2_soma_modulos_diaria_excede_10_minutos():
    """
    Tolerância diária estrita de 10 minutos somados em módulo:
    Se 4 batidas tiverem cada uma 3 minutos de desvio:
    Cada batida individual tem 3 min <= 5 min.
    Mas a soma em módulo diária é 3 + 3 + 3 + 3 = 12 min > 10 min.
    Portanto, a tolerância diária é superada e computa-se o desvio integralmente.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horarios_previstos": ["08:00", "12:00", "13:00", "17:00"],
        "banco_horas_ativo": 0
    }
    # Batidas com atrasos parciais:
    # 08:03 (+3 atraso entrada), 12:00 (0), 13:04 (+4 atraso volta almoço), 16:56 (4 saída antecipada)
    # Desvios em módulo: 3 + 0 + 4 + 4 = 11 min > 10 min.
    marcacoes = [
        "2026-10-15T08:03:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:04:00-03:00",
        "2026-10-15T16:56:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes)
    assert res["atrasos_minutos"] == 11, "Soma de desvios (11 min) > 10 min diários quebra tolerância e computa 11 min atraso"
    assert res["total_trabalhado_minutos"] == 469

def test_cenario_3_3_horas_extras_e_limite_diario():
    """
    Cenário 3.3: Horas extras e limite de 2 horas diárias (Art. 59 CLT)
    - Colaborador trabalhou 08:00 às 12:00 e 13:00 às 18:35 (575 min trabalhados).
    - Apura 95 minutos de extras (575 - 480 = 95).
    - Com banco inativo, lança em horas_extras_50_minutos.
    - Se ultrapassar 120 minutos (2h), deve gerar ocorrência de excesso de extras.
    """
    colaborador_sem_banco = {
        "jornada_diaria_minutos": 480,
        "horarios_previstos": ["08:00", "12:00", "13:00", "17:00"],
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:00:00-03:00",
        "2026-10-15T18:35:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador_sem_banco, "2026-10-15", marcacoes)
    assert res["total_trabalhado_minutos"] == 575
    assert res["horas_extras_50_minutos"] == 95
    assert not any("excesso" in inc.lower() or "art. 59" in inc.lower() for inc in res["inconsistencias"])

    # Caso com banco ativo -> lança em saldo_banco_minutos
    colaborador_com_banco = dict(colaborador_sem_banco)
    colaborador_com_banco["banco_horas_ativo"] = 1
    res_banco = CalculationEngine.apurar_dia(colaborador_com_banco, "2026-10-15", marcacoes)
    assert res_banco["saldo_banco_minutos"] == 95
    assert res_banco["horas_extras_50_minutos"] == 0

    # Caso com mais de 2 horas de extras (ex: saída às 19:15 -> 135 min extras > 120 min)
    marcacoes_excesso = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:00:00-03:00",
        "2026-10-15T19:15:00-03:00"
    ]
    res_excesso = CalculationEngine.apurar_dia(colaborador_sem_banco, "2026-10-15", marcacoes_excesso)
    assert res_excesso["horas_extras_50_minutos"] == 135
    assert any("excesso" in inc.lower() or "art. 59" in inc.lower() for inc in res_excesso["inconsistencias"])

def test_cenario_3_4_trabalho_noturno_com_hora_ficta():
    """
    Cenário 3.4: Trabalho noturno com hora ficta (fator 60 / 52,5)
    - Horário: 22:00 às 05:00 (420 minutos de relógio).
    - Fator hora ficta: 420 * 60 / 52.5 = 480 minutos.
    - Computa 480 minutos de adicional noturno.
    """
    colaborador = {
        "jornada_diaria_minutos": 420,
        "horario_entrada": "22:00",
        "horario_saida": "05:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-10T22:00:00-03:00",
        "2026-10-11T05:00:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-10", marcacoes)
    assert res["total_trabalhado_minutos"] == 420
    assert res["adicional_noturno_minutos"] == 480

def test_cenario_3_5_prorrogacao_jornada_noturna_sumula_60():
    """
    Cenário 3.5: Prorrogação da jornada noturna (Súmula 60, II do TST e Art. 73 § 5º CLT)
    - Colaborador cumpre período noturno integral (22:00 às 05:00 = 420 min -> 480 fictos)
    - E continua trabalhando até as 07:00 (mais 120 minutos prorrogados).
    - Total de adicional noturno = 480 + 120 = 600 minutos.
    - Se juridicamente configurado 'prorrogacao_com_hora_ficta=True', aplica hora ficta também no trecho prorrogado.
    """
    colaborador = {
        "jornada_diaria_minutos": 540,
        "horario_entrada": "22:00",
        "horario_saida": "07:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-10T22:00:00-03:00",
        "2026-10-11T07:00:00-03:00"
    ]
    # Padrão: trecho prorrogado recebe adicional noturno (Súmula 60)
    res_padrao = CalculationEngine.apurar_dia(colaborador, "2026-10-10", marcacoes)
    assert res_padrao["total_trabalhado_minutos"] == 540
    assert res_padrao["adicional_noturno_minutos"] == 600, (
        "Deve apurar 480 min (22h-05h fictos) + 120 min (05h-07h prorrogados) = 600 min"
    )

    # Com hora ficta na prorrogação
    colab_ficta = dict(colaborador)
    colab_ficta["prorrogacao_com_hora_ficta"] = True
    res_ficta = CalculationEngine.apurar_dia(colab_ficta, "2026-10-10", marcacoes)
    assert res_ficta["adicional_noturno_minutos"] == 617, (
        "Com hora ficta na prorrogação: 480 + round(120 * 60/52.5) = 480 + 137 = 617 min"
    )

def test_prorrogacao_sumula_60_nao_se_aplica_se_jornada_nao_cumpriu_periodo_integral():
    """
    Súmula 60, II exige que a jornada tenha sido cumprida integralmente no período noturno.
    Se o colaborador iniciou às 02:00 e saiu às 07:00 (apenas 3h no período noturno):
    Não cumpriu a jornada integral noturna; apenas o período 02:00 às 05:00 recebe adicional noturno (180 * 60/52.5 = ~206 min).
    O trecho das 05:00 às 07:00 NÃO recebe adicional noturno.
    """
    colaborador = {
        "jornada_diaria_minutos": 300,
        "horario_entrada": "02:00",
        "horario_saida": "07:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-11T02:00:00-03:00",
        "2026-10-11T07:00:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-11", marcacoes)
    # 02:00 às 05:00 = 180 min * 60/52.5 = 205.71 -> 206 min. O trecho 05h-07h não entra.
    assert res["adicional_noturno_minutos"] == 206

def test_cenario_3_8_jornada_que_atravessa_meia_noite_e_sem_falta_no_dia_seguinte():
    """
    Cenário 3.8 / FR-014: Jornada que atravessa a meia-noite
    - Jornada iniciada às 22:00 do dia 10 e encerrada às 05:00 do dia 11.
    - Atribui a jornada inteira ao dia 10 (dia de início).
    - Não gera falta no dia 11 por ausência de marcações naquele dia.
    """
    colaborador = {
        "jornada_diaria_minutos": 420,
        "horario_entrada": "22:00",
        "horario_saida": "05:00",
        "escala_tipo": "12x36",
        "banco_horas_ativo": 0
    }
    marcacoes_todas = [
        {"data_hora_marcacao": "2026-10-10T22:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-11T05:00:00-03:00"}
    ]

    # Teste de agrupamento por jornada
    agrupadas = CalculationEngine.agrupar_marcacoes_por_jornada(marcacoes_todas, colaborador)
    assert "2026-10-10" in agrupadas
    assert len(agrupadas["2026-10-10"]) == 2, "A batida de saída do dia 11 deve ser atribuída à jornada do dia 10"

    # Teste de apuração do período (dias 10 e 11)
    dias_apurados = CalculationEngine.apurar_periodo(
        colaborador=colaborador,
        data_inicio="2026-10-10",
        data_fim="2026-10-11",
        marcacoes=marcacoes_todas
    )

    dia_10 = next(d for d in dias_apurados if d["data"] == "2026-10-10")
    dia_11 = next(d for d in dias_apurados if d["data"] == "2026-10-11")

    # Dia 10 tem a jornada integral
    assert dia_10["total_trabalhado_minutos"] == 420
    assert dia_10["adicional_noturno_minutos"] == 480
    assert dia_10["eh_falta"] is False
    assert len(dia_10["inconsistencias"]) == 0

    # Dia 11 NÃO gera falta indevida
    assert dia_11["eh_falta"] is False, "O dia seguinte a jornada noturna não deve gerar falta"
    assert not any("falta" in inc.lower() for inc in dia_11["inconsistencias"])

