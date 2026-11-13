"""
Módulo de Domínio Puro para Escalas, Revezamento e Validação Legal (TASK-085 / ADR-006).

Implementa os Agregados Event-Sourced e o motor determinístico EscalasCalculationEngine
conforme a CLT (Arts. 66, 67, 386), Lei 10.101/2000, OJ 410 da SDI-1 do TST e Portaria 671.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, List, Optional

from ..core.events import AggregateRoot, DomainEvent


# ==============================================================================
# 1. Constantes e Tipos de Domínio
# ==============================================================================

TIPO_DIA_TRABALHO = "TRABALHO"
TIPO_DIA_DSR_DOMINGO = "DSR_DOMINGO"
TIPO_DIA_FOLGA_COMPENSATORIA = "FOLGA_COMPENSATORIA"
TIPO_DIA_FOLGA_SABADO_COMPENSADA = "FOLGA_SABADO_COMPENSADA"
TIPO_DIA_FERIADO = "FERIADO"
TIPO_DIA_FOLGA_CONCEDIDA = "FOLGA_CONCEDIDA"
TIPO_DIA_FOLGA_SEMANAL = "FOLGA_SEMANAL"
TIPO_DIA_FOLGA_DOMINICAL = "FOLGA_DOMINICAL"

STATUS_PENDENTE = "PENDENTE"
STATUS_APROVADO = "APROVADO"
STATUS_RECUSADO = "RECUSADO"
STATUS_CANCELADO = "CANCELADO"

TIPO_SOLICITACAO_FOLGA = "FOLGA"
TIPO_SOLICITACAO_PERMUTA = "PERMUTA"
TIPO_SOLICITACAO_DISPENSA = "DISPENSA"


@dataclass
class TurnoDTO:
    id: int
    empresa_id: int
    nome: str
    horario_inicio: str
    horario_fim: str
    duracao_minutos: int
    intervalo_minutos: int
    quorum_minimo: int
    cor_identificadora: str
    ativo: int = 1


@dataclass
class CandidatoSubstitutoDTO:
    colaborador_id: int
    nome: str
    genero: Optional[str]
    elegivel: bool
    bloqueios: List[str]
    sugestao_folga_data: Optional[str]
    sugestao_folga_dia_semana: Optional[str]
    margem_excedente_dia_folga: int


# ==============================================================================
# 2. Agregados Event-Sourced (ADR-006)
# ==============================================================================

class SolicitacaoEscalaAggregate(AggregateRoot):
    """
    Agregado Event-Sourced para solicitações de folga ou troca de turno.
    Stream canônica: solicitacao-{id}
    """
    def __init__(self, solicitacao_id: str):
        super().__init__(aggregate_type="solicitacao", aggregate_id=str(solicitacao_id))
        self.solicitacao_id = solicitacao_id
        self.colaborador_id: Optional[int] = None
        self.tipo_solicitacao: Optional[str] = None
        self.data_solicitada: Optional[str] = None
        self.turno_solicitado_id: Optional[int] = None
        self.motivo: Optional[str] = None
        self.status: str = STATUS_PENDENTE
        self.substituto_id: Optional[int] = None
        self.data_folga_compensatoria: Optional[str] = None
        self.aprovado_por_usuario_id: Optional[int] = None
        self.aprovado_em: Optional[str] = None
        self.justificativa_decisao: Optional[str] = None

    def submeter_solicitacao(
        self,
        colaborador_id: int,
        tipo_solicitacao: str,
        data_solicitada: str,
        turno_solicitado_id: int,
        motivo: str,
        metadata: Optional[dict] = None
    ) -> None:
        if self.version > 0:
            raise ValueError(f"Solicitação {self.solicitacao_id} já existe (versão {self.version}).")
        
        self.raise_event(
            event_type="SolicitacaoEscalaSubmetida",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "colaborador_id": colaborador_id,
                "tipo_solicitacao": tipo_solicitacao,
                "data_solicitada": data_solicitada,
                "turno_solicitado_id": turno_solicitado_id,
                "motivo": motivo,
                "status": STATUS_PENDENTE,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def homologar(
        self,
        substituto_id: Optional[int],
        data_folga_compensatoria: Optional[str],
        aprovado_por_usuario_id: int,
        justificativa: str,
        metadata: Optional[dict] = None
    ) -> None:
        if self.status != STATUS_PENDENTE:
            raise ValueError(f"Solicitação {self.solicitacao_id} não pode ser homologada com status '{self.status}'.")

        self.raise_event(
            event_type="SolicitacaoEscalaHomologada",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "status": STATUS_APROVADO,
                "substituto_id": substituto_id,
                "data_folga_compensatoria": data_folga_compensatoria,
                "aprovado_por_usuario_id": aprovado_por_usuario_id,
                "justificativa_decisao": justificativa,
                "aprovado_em": datetime.now().isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def recusar(
        self,
        aprovado_por_usuario_id: int,
        justificativa: str,
        metadata: Optional[dict] = None
    ) -> None:
        if self.status != STATUS_PENDENTE:
            raise ValueError(f"Solicitação {self.solicitacao_id} não pode ser recusada com status '{self.status}'.")

        self.raise_event(
            event_type="SolicitacaoEscalaRecusada",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "status": STATUS_RECUSADO,
                "aprovado_por_usuario_id": aprovado_por_usuario_id,
                "justificativa_decisao": justificativa,
                "aprovado_em": datetime.now().isoformat(),
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def on_solicitacaoescalasubmetida(self, event: DomainEvent) -> None:
        p = event.payload
        self.colaborador_id = p["colaborador_id"]
        self.tipo_solicitacao = p["tipo_solicitacao"]
        self.data_solicitada = p["data_solicitada"]
        self.turno_solicitado_id = p["turno_solicitado_id"]
        self.motivo = p["motivo"]
        self.status = p.get("status", STATUS_PENDENTE)

    def on_solicitacaoescalahomologada(self, event: DomainEvent) -> None:
        p = event.payload
        self.status = STATUS_APROVADO
        self.substituto_id = p.get("substituto_id")
        self.data_folga_compensatoria = p.get("data_folga_compensatoria")
        self.aprovado_por_usuario_id = p.get("aprovado_por_usuario_id")
        self.aprovado_em = p.get("aprovado_em")
        self.justificativa_decisao = p.get("justificativa_decisao")

    def on_solicitacaoescalarecusada(self, event: DomainEvent) -> None:
        p = event.payload
        self.status = STATUS_RECUSADO
        self.aprovado_por_usuario_id = p.get("aprovado_por_usuario_id")
        self.aprovado_em = p.get("aprovado_em")
        self.justificativa_decisao = p.get("justificativa_decisao")


class EscalaColaboradorAggregate(AggregateRoot):
    """
    Agregado Event-Sourced da agenda de escalas de um colaborador.
    Stream canônica: escala-{colaborador_id}
    """
    def __init__(self, colaborador_id: int):
        super().__init__(aggregate_type="escala", aggregate_id=str(colaborador_id))
        self.colaborador_id = colaborador_id
        # Mapeia data ('YYYY-MM-DD') -> atributos do dia
        self.dias: dict[str, dict] = {}

    def atribuir_escala_diaria(
        self,
        data: str,
        turno_id: int,
        inicio_previsto: str,
        fim_previsto: str,
        tipo_dia: str = TIPO_DIA_TRABALHO,
        origem_escala: str = "GRADE_REGULAR",
        solicitacao_origem_id: Optional[int] = None,
        metadata: Optional[dict] = None
    ) -> None:
        self.raise_event(
            event_type="EscalaDiariaAtribuida",
            payload={
                "colaborador_id": self.colaborador_id,
                "data": data,
                "turno_id": turno_id,
                "inicio_previsto": inicio_previsto,
                "fim_previsto": fim_previsto,
                "tipo_dia": tipo_dia,
                "origem_escala": origem_escala,
                "solicitacao_origem_id": solicitacao_origem_id,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def agendar_folga_compensatoria(
        self,
        data: str,
        turno_id: int,
        inicio_previsto: str,
        fim_previsto: str,
        solicitacao_origem_id: Optional[int] = None,
        metadata: Optional[dict] = None
    ) -> None:
        self.raise_event(
            event_type="FolgaCompensatoriaAgendada",
            payload={
                "colaborador_id": self.colaborador_id,
                "data": data,
                "turno_id": turno_id,
                "inicio_previsto": inicio_previsto,
                "fim_previsto": fim_previsto,
                "tipo_dia": TIPO_DIA_FOLGA_COMPENSATORIA,
                "origem_escala": "SUBSTITUICAO",
                "solicitacao_origem_id": solicitacao_origem_id,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def alocar_plantao_emergencial(
        self,
        data: str,
        turno_id: int,
        inicio_previsto: str,
        fim_previsto: str,
        motivo: str,
        metadata: Optional[dict] = None
    ) -> None:
        self.raise_event(
            event_type="PlantaoEmergencialAlocado",
            payload={
                "colaborador_id": self.colaborador_id,
                "data": data,
                "turno_id": turno_id,
                "inicio_previsto": inicio_previsto,
                "fim_previsto": fim_previsto,
                "tipo_dia": TIPO_DIA_TRABALHO,
                "origem_escala": "EMERGENCIA",
                "motivo": motivo,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def invalidar_folga_por_comparecimento(
        self,
        data: str,
        nsr: int,
        metadata: Optional[dict] = None
    ) -> None:
        self.raise_event(
            event_type="FolgaCompensatoriaInvalidadaPorComparecimento",
            payload={
                "colaborador_id": self.colaborador_id,
                "data": data,
                "nsr": nsr,
                "alerta_auditoria": "BATIDA_EM_FOLGA_COMPENSATORIA",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now()
        )

    def on_escaladiariaatribuida(self, event: DomainEvent) -> None:
        p = event.payload
        self.dias[p["data"]] = {
            "turno_id": p["turno_id"],
            "tipo_dia": p["tipo_dia"],
            "inicio_previsto": p["inicio_previsto"],
            "fim_previsto": p["fim_previsto"],
            "origem_escala": p.get("origem_escala", "GRADE_REGULAR"),
            "solicitacao_origem_id": p.get("solicitacao_origem_id"),
        }

    def on_folgacompensatoriaagendada(self, event: DomainEvent) -> None:
        p = event.payload
        self.dias[p["data"]] = {
            "turno_id": p["turno_id"],
            "tipo_dia": TIPO_DIA_FOLGA_COMPENSATORIA,
            "inicio_previsto": p["inicio_previsto"],
            "fim_previsto": p["fim_previsto"],
            "origem_escala": "SUBSTITUICAO",
            "solicitacao_origem_id": p.get("solicitacao_origem_id"),
        }

    def on_plantaoemergencialalocado(self, event: DomainEvent) -> None:
        p = event.payload
        self.dias[p["data"]] = {
            "turno_id": p["turno_id"],
            "tipo_dia": TIPO_DIA_TRABALHO,
            "inicio_previsto": p["inicio_previsto"],
            "fim_previsto": p["fim_previsto"],
            "origem_escala": "EMERGENCIA",
            "motivo": p.get("motivo"),
        }

    def on_folgacompensatoriainvalidadaporcomparecimento(self, event: DomainEvent) -> None:
        p = event.payload
        if p["data"] in self.dias:
            self.dias[p["data"]]["alerta_auditoria"] = "BATIDA_EM_FOLGA_COMPENSATORIA"


# ==============================================================================
# 3. Motor Determinístico de Regras Legais (Calculation Engine)
# ==============================================================================

class EscalasCalculationEngine:
    """
    Motor determinístico de validação legal e alocação de escalas (CLT / TST / Portaria 671).
    Isolado de frameworks ou I/O, operando sobre estruturas de dados puras.
    """

    @staticmethod
    def calcular_timestamps_turno(data_str: str, horario_inicio: str, horario_fim: str) -> tuple[datetime, datetime]:
        """
        Normaliza início e fim em datetime considerando turnos noturnos que cruzam a meia-noite.
        Ex: ('2026-11-14', '23:00', '07:00') -> ('2026-11-14 23:00', '2026-11-15 07:00')
        """
        dt_base = datetime.strptime(data_str, "%Y-%m-%d").date()
        t_ini = datetime.strptime(horario_inicio.strip(), "%H:%M").time()
        t_fim = datetime.strptime(horario_fim.strip(), "%H:%M").time()

        dt_inicio = datetime.combine(dt_base, t_ini)
        dt_fim_base = dt_base + timedelta(days=1) if t_fim <= t_ini else dt_base
        dt_fim = datetime.combine(dt_fim_base, t_fim)
        return dt_inicio, dt_fim

    @staticmethod
    def _contar_dias_consecutivos(dt_alvo: date, historico_escalas: list[dict]) -> int:
        """
        Conta quantos dias consecutivos contínuos de TRABALHO existiram imediatamente antes
        e imediatamente depois de dt_alvo.
        """
        dias_trabalho = {
            e["data"] for e in historico_escalas
            if e.get("tipo_dia") == TIPO_DIA_TRABALHO
        }

        cont_antes = 0
        cursor = dt_alvo - timedelta(days=1)
        while str(cursor) in dias_trabalho:
            cont_antes += 1
            cursor -= timedelta(days=1)

        cont_depois = 0
        cursor = dt_alvo + timedelta(days=1)
        while str(cursor) in dias_trabalho:
            cont_depois += 1
            cursor += timedelta(days=1)

        return cont_antes + cont_depois

    @staticmethod
    def _validar_interjornada_11h(
        dt_alvo: date,
        turno_alvo: dict,
        historico_escalas: list[dict]
    ) -> Optional[str]:
        """
        Valida o intervalo mínimo inegociável de 11h consecutivas entre turnos de trabalho (Art. 66 CLT).
        Calcula com base em timestamps ISO completos para turnos que cruzam a meia-noite.
        """
        alvo_ini, alvo_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            str(dt_alvo), turno_alvo["horario_inicio"], turno_alvo["horario_fim"]
        )

        for e in historico_escalas:
            if e.get("tipo_dia") != TIPO_DIA_TRABALHO:
                continue

            # Se houver inicio_previsto e fim_previsto normalizados
            if "inicio_previsto" in e and "fim_previsto" in e:
                e_ini = datetime.fromisoformat(e["inicio_previsto"])
                e_fim = datetime.fromisoformat(e["fim_previsto"])
            else:
                h_ini = e.get("horario_inicio", "08:00")
                h_fim = e.get("horario_fim", "17:00")
                e_ini, e_fim = EscalasCalculationEngine.calcular_timestamps_turno(e["data"], h_ini, h_fim)

            # Turno e terminou antes do alvo iniciar
            if e_fim <= alvo_ini:
                descanso_h = (alvo_ini - e_fim).total_seconds() / 3600.0
                if descanso_h < 11.0:
                    return f"CLT_ART_66: Descanso pré-turno de {descanso_h:.1f}h viola o mínimo legal de 11h consecutivas."

            # Turno e inicia depois do alvo terminar
            elif e_ini >= alvo_fim:
                descanso_h = (e_ini - alvo_fim).total_seconds() / 3600.0
                if descanso_h < 11.0:
                    return f"CLT_ART_66: Descanso pós-turno de {descanso_h:.1f}h viola o mínimo legal de 11h consecutivas."

        return None

    @staticmethod
    def validar_candidato_substituto(
        candidato: dict,
        data_alvo: str,
        turno_alvo: dict,
        historico_escalas: list[dict]
    ) -> tuple[bool, list[str]]:
        """
        Valida se um colaborador pode assumir um plantão sem violar a legislação.
        Aplica regime protetivo afirmativo (Art. 386 CLT) caso o gênero não esteja informado (NULL)
        e a regra dominical seja 'AUTO'.
        """
        bloqueios = []
        dt_alvo = datetime.strptime(data_alvo, "%Y-%m-%d").date()
        eh_domingo = dt_alvo.weekday() == 6

        genero = (candidato.get("genero") or "").strip().upper()
        regra = (candidato.get("regra_escala_dominical") or "AUTO").strip().upper()

        # 1. Validação Art. 386 CLT (Mulheres ou Gênero Nulo em modo protetivo afirmativo)
        deve_aplicar_386 = (regra == "QUINZENAL_ESTRITA") or (regra == "AUTO" and genero in ("F", ""))
        if eh_domingo and deve_aplicar_386:
            domingo_anterior = dt_alvo - timedelta(days=7)
            trabalhou_domingo_anterior = any(
                e["data"] == str(domingo_anterior) and e.get("tipo_dia") == TIPO_DIA_TRABALHO
                for e in historico_escalas
            )
            if trabalhou_domingo_anterior:
                bloqueios.append(
                    "CLT_ART_386: Escala quinzenal obrigatória para mulheres (Tema 1024 STF). "
                    "Colaboradora já trabalhou no domingo anterior."
                )

        # 2. Validação Homens (Lei 10.101/2000 - Máximo 3 domingos trabalhados no mês)
        deve_aplicar_lei_10101 = (regra == "MENSAL_LEI_10101") or (regra == "AUTO" and genero == "M")
        if eh_domingo and deve_aplicar_lei_10101:
            domingos_trabalhados = sum(
                1 for e in historico_escalas
                if e.get("tipo_dia") == TIPO_DIA_TRABALHO
                and datetime.strptime(e["data"], "%Y-%m-%d").date().weekday() == 6
                and datetime.strptime(e["data"], "%Y-%m-%d").date().month == dt_alvo.month
                and datetime.strptime(e["data"], "%Y-%m-%d").date().year == dt_alvo.year
            )
            if domingos_trabalhados >= 3:
                bloqueios.append(
                    "LEI_10101: Limite legal de 3 domingos trabalhados no mês atingido para colaborador masculino."
                )

        # 3. Validação OJ 410 SDI-1 TST (Máximo de 6 dias consecutivos de trabalho)
        dias_consecutivos = EscalasCalculationEngine._contar_dias_consecutivos(dt_alvo, historico_escalas)
        if dias_consecutivos >= 6:
            bloqueios.append(
                f"OJ_410_TST: Alocação causaria {dias_consecutivos + 1} dias contínuos sem descanso semanal "
                "(limite máximo de 6 dias antes do repouso obrigatório)."
            )

        # 4. Validação Art. 66 CLT (Descanso Interjornada de 11 Horas com turnos noturnos)
        bloqueio_11h = EscalasCalculationEngine._validar_interjornada_11h(dt_alvo, turno_alvo, historico_escalas)
        if bloqueio_11h:
            bloqueios.append(bloqueio_11h)

        return (len(bloqueios) == 0, bloqueios)

    @staticmethod
    def sugerir_dia_folga_compensatoria(
        substituto_id: int,
        data_domingo: str,
        escalas_semana: list[dict],
        turnos_meta: dict[int, int],
        data_referencia_hoje: Optional[date] = None
    ) -> tuple[Optional[str], int]:
        """
        Identifica o melhor dia útil FUTURO da mesma semana civil para a folga compensatória.
        Trava temporal estrita: dias anteriores ou iguais a hoje são descartados.
        Retorna (data_sugerida: 'YYYY-MM-DD', margem_excedente: int) ou (None, 0) se não houver dia viável.
        """
        hoje = data_referencia_hoje or datetime.now().date()
        dt_dom = datetime.strptime(data_domingo, "%Y-%m-%d").date()
        inicio_semana = dt_dom - timedelta(days=6) # Segunda a Sábado

        candidatos_dia = []

        for offset in range(6): # 0 = Seg, 1 = Ter, 2 = Qua, 3 = Qui, 4 = Sex, 5 = Sab
            dia_atual = inicio_semana + timedelta(days=offset)
            if dia_atual <= hoje:
                continue  # Nunca alocar folga compensatória no passado

            dia_str = str(dia_atual)

            # Verifica se o substituto tem escala de trabalho planejada para esse dia
            escala_substituto = next(
                (e for e in escalas_semana if e.get("colaborador_id") == substituto_id and e.get("data") == dia_str),
                None
            )
            if escala_substituto and escala_substituto.get("tipo_dia") == TIPO_DIA_TRABALHO:
                turno_id = escala_substituto["turno_id"]
                meta = turnos_meta.get(turno_id, 4)
                escalados_no_turno = sum(
                    1 for e in escalas_semana
                    if e.get("data") == dia_str and e.get("turno_id") == turno_id and e.get("tipo_dia") == TIPO_DIA_TRABALHO
                )
                margem = escalados_no_turno - meta # Margem restante se o substituto folgar

                if margem >= 0:
                    candidatos_dia.append((dia_str, margem))
            elif not escala_substituto:
                candidatos_dia.append((dia_str, 0))

        if not candidatos_dia:
            return (None, 0)

        # Escolhe o dia com maior sobra de capacidade
        candidatos_dia.sort(key=lambda x: x[1], reverse=True)
        return candidatos_dia[0]
