import pytest
from datetime import datetime
from backend.calculation_engine import CalculationEngine

def test_cenario_3_6_intervalo_intrajornada_insuficiente_jornada_acima_6h():
    """
    Cenário 3.6: Intervalo intrajornada insuficiente (Art. 71, § 4º da CLT)
    - Jornada > 6 horas (ex: 8h30 = 510 min).
    - Intervalo registrado: 30 minutos (12:00 às 12:30), quando o mínimo legal é de 60 minutos.
    - Ocorrência gerada: 'INTERVALO_INSUFICIENTE: 30 minutos suprimidos (mínimo de 60 min)'
    - Apuração: intervalo_suprimido_minutos = 30 e indenizacao_intervalo_minutos = 45 (30 * 1.5).
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horarios_previstos": ["08:00", "12:00", "13:00", "17:00"],
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T12:30:00-03:00",
        "2026-10-15T17:00:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes)

    assert res["intervalo_suprimido_minutos"] == 30
    assert res["indenizacao_intervalo_minutos"] == 45
    assert any(
        "INTERVALO_INSUFICIENTE: 30 minutos suprimidos (mínimo de 60 min)" in inc
        for inc in res["inconsistencias"]
    )

def test_intervalo_intrajornada_cumprido_integralmente():
    """
    Quando o colaborador cumpre o intervalo intrajornada mínimo legal (>= 60 min para jornada > 6h):
    - intervalo_suprimido_minutos = 0
    - indenizacao_intervalo_minutos = 0
    - Nenhuma ocorrência de INTERVALO_INSUFICIENTE.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horarios_previstos": ["08:00", "12:00", "13:00", "17:00"],
        "banco_horas_ativo": 0
    }
    marcacoes = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:00:00-03:00",
        "2026-10-15T17:00:00-03:00"
    ]
    res = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes)

    assert res["intervalo_suprimido_minutos"] == 0
    assert res["indenizacao_intervalo_minutos"] == 0
    assert not any("INTERVALO_INSUFICIENTE" in inc for inc in res["inconsistencias"])

def test_intervalo_intrajornada_jornada_entre_4_e_6_horas():
    """
    Jornada entre 4 e 6 horas (Art. 71, § 1º da CLT):
    - Exige intervalo mínimo de 15 minutos.
    - Se cumprir apenas 5 minutos: 10 minutos suprimidos e indenização de 15 min (round(10 * 1.5)).
    - Se cumprir 15 minutos: sem supressão.
    """
    colaborador = {
        "jornada_diaria_minutos": 300,
        "banco_horas_ativo": 0
    }

    # Caso A: Intervalo de 5 minutos (11:00 às 11:05) em jornada de 5h
    marcacoes_insuficiente = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T11:00:00-03:00",
        "2026-10-15T11:05:00-03:00",
        "2026-10-15T13:05:00-03:00"
    ]
    res_a = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_insuficiente)
    assert res_a["intervalo_suprimido_minutos"] == 10
    assert res_a["indenizacao_intervalo_minutos"] == 15
    assert any(
        "INTERVALO_INSUFICIENTE: 10 minutos suprimidos (mínimo de 15 min)" in inc
        for inc in res_a["inconsistencias"]
    )

    # Caso B: Intervalo de 15 minutos (11:00 às 11:15) em jornada de 5h
    marcacoes_ok = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T11:00:00-03:00",
        "2026-10-15T11:15:00-03:00",
        "2026-10-15T13:15:00-03:00"
    ]
    res_b = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_ok)
    assert res_b["intervalo_suprimido_minutos"] == 0
    assert res_b["indenizacao_intervalo_minutos"] == 0
    assert not any("INTERVALO_INSUFICIENTE" in inc for inc in res_b["inconsistencias"])

def test_cenario_3_7_descanso_interjornada_inferior_11h():
    """
    Cenário 3.7: Intervalo entre jornadas (Art. 66 da CLT)
    - Saída no dia 15/10 às 23:00 e entrada seguinte no dia 16/10 às 07:00 (8 horas de descanso = 480 min).
    - Descanso inferior a 11 horas (660 minutos), diferença de 180 minutos (3 horas).
    - No retorno de apurar_periodo, a jornada do dia 16/10 deve conter a ocorrência:
      'INTERJORNADA_INFERIOR_11H: descanso de 8h00m inferior ao limite legal de 11h (diferença: 180 minutos)'
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horario_entrada": "08:00",
        "horario_saida": "17:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        # Dia 1 (15/10): Saída às 23:00
        {"data_hora_marcacao": "2026-10-15T14:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-15T23:00:00-03:00"},
        # Dia 2 (16/10): Entrada às 07:00 (8h após saída do dia anterior)
        {"data_hora_marcacao": "2026-10-16T07:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-16T16:00:00-03:00"}
    ]

    dias = CalculationEngine.apurar_periodo(
        colaborador=colaborador,
        data_inicio="2026-10-15",
        data_fim="2026-10-16",
        marcacoes=marcacoes
    )

    dia_15 = next(d for d in dias if d["data"] == "2026-10-15")
    dia_16 = next(d for d in dias if d["data"] == "2026-10-16")

    # Dia 15 não tem violação interjornada
    assert not any("INTERJORNADA_INFERIOR_11H" in inc for inc in dia_15["inconsistencias"])

    # Dia 16 deve apontar a violação do descanso prévio
    assert any(
        "INTERJORNADA_INFERIOR_11H: descanso de 8h00m inferior ao limite legal de 11h (diferença: 180 minutos)" in inc
        for inc in dia_16["inconsistencias"]
    )

def test_descanso_interjornada_regular_acima_11h():
    """
    Descanso entre jornadas regular (>= 11 horas):
    - Saída no dia 15/10 às 18:00 e entrada seguinte no dia 16/10 às 08:00 (14 horas de descanso = 840 min).
    - Não deve emitir ocorrência INTERJORNADA_INFERIOR_11H.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horario_entrada": "08:00",
        "horario_saida": "17:00",
        "banco_horas_ativo": 0
    }
    marcacoes = [
        {"data_hora_marcacao": "2026-10-15T09:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-15T18:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-16T08:00:00-03:00"},
        {"data_hora_marcacao": "2026-10-16T17:00:00-03:00"}
    ]

    dias = CalculationEngine.apurar_periodo(
        colaborador=colaborador,
        data_inicio="2026-10-15",
        data_fim="2026-10-16",
        marcacoes=marcacoes
    )

    dia_15 = next(d for d in dias if d["data"] == "2026-10-15")
    dia_16 = next(d for d in dias if d["data"] == "2026-10-16")

    assert not any("INTERJORNADA_INFERIOR_11H" in inc for inc in dia_15["inconsistencias"])
    assert not any("INTERJORNADA_INFERIOR_11H" in inc for inc in dia_16["inconsistencias"])

def test_excesso_horas_extras_ocorrencia_art_59():
    """
    Art. 59 da CLT: limite legal diário de 2 horas extras (120 minutos).
    - Quando o total de horas extras diárias exceder 120 minutos (ex: 135 min extras):
      Gera ocorrência: 'EXCESSO_HORAS_EXTRAS: 135 minutos extras excedem o limite legal diário de 2 horas (Art. 59 CLT)'
    - Quando for até 120 minutos (ex: 90 min extras): não gera ocorrência.
    """
    colaborador = {
        "jornada_diaria_minutos": 480,
        "horarios_previstos": ["08:00", "12:00", "13:00", "17:00"],
        "banco_horas_ativo": 0
    }

    # Caso A: 135 minutos de extras (saída às 19:15)
    marcacoes_excesso = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:00:00-03:00",
        "2026-10-15T19:15:00-03:00"
    ]
    res_excesso = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_excesso)
    assert res_excesso["horas_extras_50_minutos"] == 135
    assert any(
        "EXCESSO_HORAS_EXTRAS: 135 minutos extras excedem o limite legal diário de 2 horas (Art. 59 CLT)" in inc
        for inc in res_excesso["inconsistencias"]
    )

    # Caso B: 90 minutos de extras (saída às 18:30) <= 120 min
    marcacoes_normal = [
        "2026-10-15T08:00:00-03:00",
        "2026-10-15T12:00:00-03:00",
        "2026-10-15T13:00:00-03:00",
        "2026-10-15T18:30:00-03:00"
    ]
    res_normal = CalculationEngine.apurar_dia(colaborador, "2026-10-15", marcacoes_normal)
    assert res_normal["horas_extras_50_minutos"] == 90
    assert not any("EXCESSO_HORAS_EXTRAS" in inc for inc in res_normal["inconsistencias"])
