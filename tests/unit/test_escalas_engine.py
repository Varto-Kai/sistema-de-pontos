"""
Testes Unitários Automatizados para o Motor de Escalas e Agregados Event-Sourced (TASK-085).

Cobre exaustivamente:
- CLT Art. 386 (Mulheres / Proteção afirmativa para gênero NULL)
- Lei 10.101/2000 (Limite de 3 domingos no mês para homens)
- OJ 410 SDI-1 TST (Máximo de 6 dias consecutivos trabalhados)
- CLT Art. 66 (Interjornada de 11h com turnos noturnos que cruzam a meia-noite)
- Trava temporal da sugestão de folga compensatória na mesma semana civil
- Ciclo de vida dos Agregados Event-Sourced (SolicitacaoEscalaAggregate / EscalaColaboradorAggregate)
"""
from datetime import date
import pytest

from backend.domains.escalas import (
    EscalaColaboradorAggregate,
    EscalasCalculationEngine,
    SolicitacaoEscalaAggregate,
    STATUS_APROVADO,
    STATUS_PENDENTE,
    STATUS_RECUSADO,
    TIPO_DIA_FOLGA_COMPENSATORIA,
    TIPO_DIA_TRABALHO,
)


# ==============================================================================
# 1. Testes de Invariantes Legais (EscalasCalculationEngine)
# ==============================================================================

def test_art_386_mulher_bloqueada_se_trabalhou_domingo_anterior():
    """Mulher não pode trabalhar 2 domingos consecutivos (CLT Art. 386 / Tema 1024 STF)."""
    candidato = {"colaborador_id": 10, "nome": "Mariana", "genero": "F", "regra_escala_dominical": "AUTO"}
    data_alvo = "2026-11-15" # Domingo
    domingo_anterior = "2026-11-08" # Domingo anterior
    turno = {"horario_inicio": "07:00", "horario_fim": "15:20"}

    historico = [
        {"data": domingo_anterior, "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"}
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_alvo, turno, historico
    )

    assert not elegivel
    assert any("CLT_ART_386" in b for b in bloqueios)


def test_art_386_genero_nulo_recebe_protecao_afirmativa():
    """Se genero for NULL e regra for AUTO, aplica o regime mais protetivo (Art. 386)."""
    candidato = {"colaborador_id": 11, "nome": "Alexandre (Cadastro Incompleto)", "genero": None, "regra_escala_dominical": "AUTO"}
    data_alvo = "2026-11-15" # Domingo
    domingo_anterior = "2026-11-08"
    turno = {"horario_inicio": "07:00", "horario_fim": "15:20"}

    historico = [
        {"data": domingo_anterior, "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"}
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_alvo, turno, historico
    )

    assert not elegivel
    assert any("CLT_ART_386" in b for b in bloqueios)


def test_art_386_mulher_liberada_em_revezamento_quinzenal():
    """Mulher que folgou no domingo anterior está elegível para o domingo atual."""
    candidato = {"colaborador_id": 12, "nome": "Carla", "genero": "F", "regra_escala_dominical": "AUTO"}
    data_alvo = "2026-11-15" # Domingo
    domingo_anterior = "2026-11-08"
    turno = {"horario_inicio": "07:00", "horario_fim": "15:20"}

    historico = [
        {"data": domingo_anterior, "tipo_dia": "DSR_DOMINGO", "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-13", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-14", "tipo_dia": "FOLGA_COMPENSATORIA", "horario_inicio": "07:00", "horario_fim": "15:20"},
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_alvo, turno, historico
    )

    assert elegivel
    assert len(bloqueios) == 0


def test_lei_10101_homem_limite_3_domingos_mes():
    """Homem pode fazer até 3 domingos no mês, sendo bloqueado no 4º domingo (Lei 10.101/2000)."""
    candidato = {"colaborador_id": 20, "nome": "Roberto", "genero": "M", "regra_escala_dominical": "AUTO"}
    data_alvo = "2026-11-22" # 4º domingo
    turno = {"horario_inicio": "07:00", "horario_fim": "15:20"}

    historico = [
        {"data": "2026-11-01", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-08", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-15", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-21", "tipo_dia": "FOLGA_COMPENSATORIA", "horario_inicio": "07:00", "horario_fim": "15:20"},
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_alvo, turno, historico
    )

    assert not elegivel
    assert any("LEI_10101" in b for b in bloqueios)


def test_oj_410_bloqueia_mais_de_6_dias_consecutivos():
    """Trabalho por 6 dias contínuos impede alocação no 7º dia sem folga prévia (OJ 410 SDI-1 TST)."""
    candidato = {"colaborador_id": 30, "nome": "Felipe", "genero": "M", "regra_escala_dominical": "AUTO"}
    data_alvo = "2026-11-15" # Domingo
    turno = {"horario_inicio": "07:00", "horario_fim": "15:20"}

    # Trabalhou de segunda (09) a sábado (14) = 6 dias ininterruptos
    historico = [
        {"data": "2026-11-09", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-10", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-11", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-12", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-13", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
        {"data": "2026-11-14", "tipo_dia": TIPO_DIA_TRABALHO, "horario_inicio": "07:00", "horario_fim": "15:20"},
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_alvo, turno, historico
    )

    assert not elegivel
    assert any("OJ_410_TST" in b for b in bloqueios)


def test_art_66_bloqueia_interjornada_inferior_11h_com_turno_noturno():
    """Turno de Madrugada (23:00 - 07:00) saindo sábado bloqueia turno sábado às 15:00 (descanso = 8h < 11h)."""
    candidato = {"colaborador_id": 40, "nome": "Carlos Noturno", "genero": "M", "regra_escala_dominical": "AUTO"}
    data_sabado = "2026-11-14"
    turno_tarde = {"horario_inicio": "15:00", "horario_fim": "23:20"}

    # Turno anterior: começou sexta 23:00 e terminou sábado 07:00
    historico = [
        {
            "data": "2026-11-13",
            "tipo_dia": TIPO_DIA_TRABALHO,
            "inicio_previsto": "2026-11-13T23:00:00",
            "fim_previsto": "2026-11-14T07:00:00"
        }
    ]

    elegivel, bloqueios = EscalasCalculationEngine.validar_candidato_substituto(
        candidato, data_sabado, turno_tarde, historico
    )

    assert not elegivel
    assert any("CLT_ART_66" in b for b in bloqueios)


def test_sugestao_folga_compensatoria_trava_temporal():
    """Sugestão de folga compensatória nunca aloca dia útil no passado ou no dia atual."""
    hoje = date(2026, 11, 12) # Quinta-feira
    domingo = "2026-11-15"
    substituto_id = 50

    # Semana civil: 09/11 (Seg), 10/11 (Ter), 11/11 (Qua), 12/11 (Qui), 13/11 (Sex), 14/11 (Sab)
    # Suponha que Quarta-feira (11/11) tivesse margem 3, mas já passou em relação a 'hoje' (12/11).
    # Sexta-feira (13/11) tem margem 1 e é futura.
    escalas_semana = [
        {"colaborador_id": substituto_id, "data": "2026-11-11", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 99, "data": "2026-11-11", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 98, "data": "2026-11-11", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 97, "data": "2026-11-11", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 96, "data": "2026-11-11", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO}, # 5 atendentes, meta 4 -> margem 1

        {"colaborador_id": substituto_id, "data": "2026-11-13", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 99, "data": "2026-11-13", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 98, "data": "2026-11-13", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 97, "data": "2026-11-13", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO},
        {"colaborador_id": 96, "data": "2026-11-13", "turno_id": 1, "tipo_dia": TIPO_DIA_TRABALHO}, # 5 atendentes, meta 4 -> margem 1
    ]
    turnos_meta = {1: 4}

    data_sugerida, margem = EscalasCalculationEngine.sugerir_dia_folga_compensatoria(
        substituto_id, domingo, escalas_semana, turnos_meta, data_referencia_hoje=hoje
    )

    # Não pode sugerir quarta-feira (11/11), deve sugerir sexta-feira (13/11)
    assert data_sugerida == "2026-11-13"
    assert margem >= 0


# ==============================================================================
# 2. Testes dos Agregados Event-Sourced (ADR-006)
# ==============================================================================

def test_solicitacao_escala_aggregate_lifecycle():
    """Valida emissão de eventos e transições de estado do SolicitacaoEscalaAggregate."""
    agg = SolicitacaoEscalaAggregate("solic-101")
    assert agg.version == 0
    assert agg.status == STATUS_PENDENTE

    agg.submeter_solicitacao(
        colaborador_id=1,
        tipo_solicitacao="FOLGA_DOMINGO",
        data_solicitada="2026-11-15",
        turno_solicitado_id=1,
        motivo="Compromisso familiar inadiável"
    )

    assert agg.version == 1
    assert len(agg.get_uncommitted_events()) == 1
    assert agg.get_uncommitted_events()[0].event_type == "SolicitacaoEscalaSubmetida"
    assert agg.colaborador_id == 1
    assert agg.status == STATUS_PENDENTE

    # Homologação
    agg.homologar(
        substituto_id=2,
        data_folga_compensatoria="2026-11-13",
        aprovado_por_usuario_id=99,
        justificativa="Aprovado com cobertura do substituto"
    )

    assert agg.version == 2
    assert agg.status == STATUS_APROVADO
    assert agg.substituto_id == 2
    assert agg.data_folga_compensatoria == "2026-11-13"


def test_escala_colaborador_aggregate_replay():
    """Valida reconstituição de estado por Replay de eventos no EscalaColaboradorAggregate."""
    agg = EscalaColaboradorAggregate(colaborador_id=42)

    agg.atribuir_escala_diaria(
        data="2026-11-15",
        turno_id=1,
        inicio_previsto="2026-11-15T07:00:00",
        fim_previsto="2026-11-15T15:20:00",
        tipo_dia=TIPO_DIA_TRABALHO
    )

    agg.agendar_folga_compensatoria(
        data="2026-11-18",
        turno_id=1,
        inicio_previsto="2026-11-18T07:00:00",
        fim_previsto="2026-11-18T15:20:00"
    )

    events = agg.get_uncommitted_events()
    assert len(events) == 2

    # Hidratação em nova instância a partir dos eventos (Replay)
    agg_reconstituted = EscalaColaboradorAggregate(colaborador_id=42)
    agg_reconstituted.hydrate(events)

    assert agg_reconstituted.version == 2
    assert agg_reconstituted.dias["2026-11-15"]["tipo_dia"] == TIPO_DIA_TRABALHO
    assert agg_reconstituted.dias["2026-11-18"]["tipo_dia"] == TIPO_DIA_FOLGA_COMPENSATORIA
