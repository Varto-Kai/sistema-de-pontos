"""
Módulo de Domínio Puro para Escalas, Revezamento e Validação Legal (TASK-085 / ADR-006).

Implementa os Agregados Event-Sourced e o motor determinístico EscalasCalculationEngine
conforme a CLT (Arts. 66, 67, 386), Lei 10.101/2000, OJ 410 da SDI-1 do TST e Portaria 671.
"""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, List, Optional

from ..core.events import AggregateRoot, DomainEvent, EventStorePort, OptimisticConcurrencyError
from ..core.exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    ResourceNotFoundError,
    UnprocessableDomainError,
)
from ..core.ports import ColaboradoresRepositoryPort, EscalasProjectionPort, IdentidadeRepositoryPort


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

# Textos Oficiais de Apoio Legal (CLT / TST) para Tooltips Interativos
TEXTOS_LEGAIS = {
    "CLT_ART_386_MULHERES": {
        "artigo": "Art. 386 da CLT (STF Tema 1024)",
        "titulo": "Revezamento Quinzenal aos Domingos para Mulheres",
        "texto": (
            "Havendo trabalho aos domingos, será organizada uma escala de revezamento quinzenal, "
            "que favoreça o repouso dominical para as empregadas mulheres. "
            "O STF confirmou a constitucionalidade da norma no Tema 1024 com repercussão geral."
        ),
    },
    "LEI_10101_DOMINGOS_HOMEM": {
        "artigo": "Lei nº 10.101/2000, Art. 6º, Parágrafo Único",
        "titulo": "Frequência Máxima de Domingos Trabalhados",
        "texto": (
            "O repouso semanal remunerado deverá coincidir, pelo menos uma vez no período máximo de "
            "três semanas, com o domingo, respeitadas as demais normas de proteção ao trabalho."
        ),
    },
    "OJ_410_TST_6_DIAS_CONSECUTIVOS": {
        "artigo": "OJ nº 410 da SDI-1 do TST",
        "titulo": "Repouso Semanal Após o 7º Dia Consecutivo",
        "texto": (
            "Viola o art. 7º, XV, da CF a concessão de repouso semanal remunerado após o 7º dia consecutivo "
            "de trabalho, importando no seu pagamento em dobro (Súmula 146 do TST)."
        ),
    },
    "CLT_ART_66_INTERJORNADA_11H": {
        "artigo": "Art. 66 da CLT",
        "titulo": "Intervalo Interjornada de 11 Horas",
        "texto": (
            "Entre duas jornadas de trabalho haverá um período mínimo de 11 (onze) horas "
            "consecutivas para descanso."
        ),
    },
    "SUMULA_146_TST_FOLGA_COMPENSATORIA": {
        "artigo": "Súmula nº 146 do TST",
        "titulo": "Compensação de Domingo na Mesma Semana Civil",
        "texto": (
            "O trabalho prestado em domingos e feriados, não compensado na mesma semana civil, "
            "deve ser pago em dobro, sem prejuízo da remuneração relativa ao repouso semanal."
        ),
    },
}


def mapear_explicacao_legal(motivo: str) -> Optional[dict]:
    """
    Mapeia um motivo de ineligibilidade retornado pelo motor de cálculo para o verbete legal correspondente.
    Trata tanto prefixos das regras (ex: 'CLT_ART_386: ...') quanto chaves canônicas (ex: 'CLT_ART_386_MULHERES').
    """
    if not motivo:
        return None
    if motivo in TEXTOS_LEGAIS:
        return TEXTOS_LEGAIS[motivo]
    prefixo = motivo.split(":")[0].strip()
    mapeamento = {
        "CLT_ART_386": "CLT_ART_386_MULHERES",
        "LEI_10101": "LEI_10101_DOMINGOS_HOMEM",
        "OJ_410_TST": "OJ_410_TST_6_DIAS_CONSECUTIVOS",
        "CLT_ART_66": "CLT_ART_66_INTERJORNADA_11H",
        "SUMULA_146_TST": "SUMULA_146_TST_FOLGA_COMPENSATORIA",
    }
    chave = mapeamento.get(prefixo)
    if chave and chave in TEXTOS_LEGAIS:
        return TEXTOS_LEGAIS[chave]
    return None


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


# ==============================================================================
# 4. Funções de Domínio e Casos de Uso (Orquestração de Escalas & Event Sourcing)
# ==============================================================================

def obter_heatmap_mensal_dominio(
    mes_ano: str,
    empresa_id: Optional[int],
    turno_id: Optional[int],
    proj_repo: EscalasProjectionPort,
) -> dict:
    """
    Orquestra a matriz diária de alocação de plantões do mês (Heatmap Operacional),
    totalizando colaboradores escalados por turno vs quórum mínimo operacional.
    """
    turnos = proj_repo.obter_turnos(empresa_id=empresa_id)
    grade_bruta = proj_repo.obter_grade_mes(mes_ano=mes_ano, empresa_id=empresa_id, turno_id=turno_id)

    # Determinar todos os dias do mês
    ano, mes = map(int, mes_ano.split("-"))
    primeiro_dia = date(ano, mes, 1)
    if mes == 12:
        ultimo_dia = date(ano + 1, 1, 1) - timedelta(days=1)
    else:
        ultimo_dia = date(ano, mes + 1, 1) - timedelta(days=1)

    # Indexar escalas existentes por dia e turno
    grade_por_dia_turno: dict[str, dict[int, list]] = {}
    for item in grade_bruta:
        d = item["data"]
        t_id = item["turno_id"]
        if d not in grade_por_dia_turno:
            grade_por_dia_turno[d] = {}
        if t_id not in grade_por_dia_turno[d]:
            grade_por_dia_turno[d][t_id] = []
        grade_por_dia_turno[d][t_id].append(item)

    dias_resultado = []
    dia_cursor = primeiro_dia
    while dia_cursor <= ultimo_dia:
        data_str = dia_cursor.isoformat()
        is_domingo = (dia_cursor.weekday() == 6)
        turnos_do_dia = []

        turnos_a_iterar = [t for t in turnos if (turno_id is None or t["id"] == turno_id)]
        for t in turnos_a_iterar:
            t_id = t["id"]
            alocados = grade_por_dia_turno.get(data_str, {}).get(t_id, [])
            # Filtrar somente quem está efetivamente trabalhando no turno
            trabalhando = [x for x in alocados if x.get("tipo_dia") == TIPO_DIA_TRABALHO]
            total_escalado = len(trabalhando)
            minimo = t.get("quorum_minimo") or t.get("minimo_operacional") or 3

            if total_escalado >= minimo:
                status_quorum = "OK"
            elif total_escalado == max(0, minimo - 1):
                status_quorum = "ATENCAO"
            else:
                status_quorum = "CRITICO"

            turnos_do_dia.append({
                "turno_id": t_id,
                "turno_nome": t["nome"],
                "horario_inicio": t["horario_inicio"],
                "horario_fim": t["horario_fim"],
                "minimo_operacional": minimo,
                "total_escalado": total_escalado,
                "status_quorum": status_quorum,
                "colaboradores": [
                    {
                        "colaborador_id": x["colaborador_id"],
                        "nome": x.get("colaborador_nome", f"Colaborador {x['colaborador_id']}"),
                        "tipo_dia": x.get("tipo_dia"),
                        "origem_escala": x.get("origem_escala"),
                    }
                    for x in alocados
                ],
            })

        dias_resultado.append({
            "data": data_str,
            "dia_semana": dia_cursor.weekday(),
            "dia_mes": dia_cursor.day,
            "is_domingo": is_domingo,
            "turnos": turnos_do_dia,
        })
        dia_cursor += timedelta(days=1)

    return {
        "mes_ano": mes_ano,
        "total_dias": len(dias_resultado),
        "turnos_configurados": turnos,
        "dias": dias_resultado,
    }


def buscar_substitutos_elegiveis_dominio(
    colaborador_solicitante_id: int,
    data: str,
    turno_id: int,
    empresa_id: Optional[int],
    proj_repo: EscalasProjectionPort,
    identidade_repo: IdentidadeRepositoryPort,
) -> dict:
    """
    Avalia e ranqueia todos os colaboradores como substitutos para a data e turno,
    executando as validações legais estritas (Art. 386 CLT, Lei 10.101/2000, OJ 410 SDI-1 TST, Art. 66 CLT),
    resolvendo o mapeamento canônico de textos legais e sugerindo o dia ideal de folga compensatória.
    """
    turno = proj_repo.obter_turno_por_id(turno_id)
    if not turno:
        raise ResourceNotFoundError("Turno não encontrado.")

    turnos_ativos = proj_repo.obter_turnos(empresa_id=empresa_id)
    turnos_meta = {t["id"]: t.get("quorum_minimo", 4) for t in turnos_ativos}

    todos_colaboradores = identidade_repo.listar_colaboradores_visiveis(role="admin", colaborador_id=None)

    dt_alvo = date.fromisoformat(data)
    janela_inicio = (dt_alvo - timedelta(days=15)).isoformat()
    janela_fim = (dt_alvo + timedelta(days=15)).isoformat()

    segunda_feira = dt_alvo - timedelta(days=dt_alvo.weekday())
    domingo_semana = segunda_feira + timedelta(days=6)
    escalas_mes = proj_repo.obter_grade_mes(mes_ano=data[:7], empresa_id=empresa_id)
    escalas_semana = [
        e for e in escalas_mes
        if segunda_feira.isoformat() <= e.get("data", "") <= domingo_semana.isoformat()
    ]

    candidatos_resultado = []

    for colab in todos_colaboradores:
        colab_id = colab["id"]
        if colab_id == colaborador_solicitante_id:
            continue

        escalas_candidato = proj_repo.obter_escalas_colaborador(colab_id, janela_inicio, janela_fim)

        elegivel, motivos = EscalasCalculationEngine.validar_candidato_substituto(
            candidato=colab,
            data_alvo=data,
            turno_alvo=turno,
            historico_escalas=escalas_candidato,
        )

        dia_sugerido_folga = None
        if elegivel:
            ref_hoje = min(date.today(), dt_alvo - timedelta(days=1))
            dia_sug, _ = EscalasCalculationEngine.sugerir_dia_folga_compensatoria(
                substituto_id=colab_id,
                data_domingo=data,
                escalas_semana=escalas_semana,
                turnos_meta=turnos_meta,
                data_referencia_hoje=ref_hoje,
            )
            dia_sugerido_folga = dia_sug

        # Mapeamento correto de textos legais (CLT / TST)
        explicacoes = [
            exp for m in motivos
            if (exp := mapear_explicacao_legal(m)) is not None
        ]

        dias_trabalhados = sum(
            1 for e in escalas_candidato
            if e.get("tipo_dia") == TIPO_DIA_TRABALHO and e.get("data", "").startswith(data[:7])
        )

        candidatos_resultado.append({
            "colaborador_id": colab_id,
            "nome": colab["nome"],
            "cargo": colab.get("cargo", "Operador de Suporte"),
            "genero": colab.get("genero"),
            "regra_escala_dominical": colab.get("regra_escala_dominical", "AUTO"),
            "elegivel": elegivel,
            "motivos_ineligibilidade": motivos,
            "explicacoes_legais": explicacoes,
            "dia_sugerido_folga_compensatoria": dia_sugerido_folga,
            "plantões_no_mes": dias_trabalhados,
        })

    candidatos_resultado.sort(key=lambda c: (not c["elegivel"], c["plantões_no_mes"], c["nome"]))

    return {
        "data": data,
        "turno": turno,
        "total_avaliados": len(candidatos_resultado),
        "total_elegiveis": sum(1 for c in candidatos_resultado if c["elegivel"]),
        "candidatos": candidatos_resultado,
    }


def submeter_solicitacao_escala_dominio(
    colaborador_id: int,
    tipo_solicitacao: str,
    data_original: str,
    turno_id: int,
    motivo: Optional[str],
    antecedencia_horas: Optional[int],
    user: dict,
    proj_repo: EscalasProjectionPort,
    event_store: EventStorePort,
) -> dict:
    """
    Submete uma solicitação de permuta ou folga operacional.
    Persiste o evento SolicitacaoEscalaSubmetida no Event Store e projeta no Read Model.
    """
    if user.get("role") == "colaborador" and user.get("colaborador_id") != colaborador_id:
        raise ForbiddenError("Colaboradores só podem abrir solicitações para si mesmos.")

    turno = proj_repo.obter_turno_por_id(turno_id)
    if not turno:
        raise ResourceNotFoundError("Turno não encontrado.")

    solic_id = int(datetime.now().strftime("%y%m%d%H%M%S")) + (colaborador_id % 100)

    agg = SolicitacaoEscalaAggregate(solicitacao_id=solic_id)
    agg.submeter_solicitacao(
        colaborador_id=colaborador_id,
        tipo_solicitacao=tipo_solicitacao,
        data_solicitada=data_original,
        turno_solicitado_id=turno_id,
        motivo=motivo or "",
        metadata={"antecedencia_horas": antecedencia_horas or 48},
    )

    uncommitted = agg.get_uncommitted_events()
    stream_id = f"solicitacao-{solic_id}"
    event_store.append_to_stream(stream_id, uncommitted, expected_version=0)
    agg.mark_changes_as_committed()

    for evt in uncommitted:
        proj_repo.projetar_evento_escala(evt)

    return {
        "sucesso": True,
        "solicitacao_id": solic_id,
        "status": "PENDENTE",
        "mensagem": "Solicitação submetida com sucesso para avaliação da supervisão.",
    }


def homologar_solicitacao_escala_dominio(
    solicitacao_id: int,
    status: str,
    aprovador_usuario_id: int,
    expected_version: Optional[int],
    proj_repo: EscalasProjectionPort,
    event_store: EventStorePort,
    substituto_id: Optional[int] = None,
    data_folga_compensatoria: Optional[str] = None,
    turno_folga_id: Optional[int] = None,
    justificativa_supervisor: Optional[str] = None,
) -> dict:
    """
    Homologação ou Recusa de solicitação pelo supervisor.
    Aplica Concorrência Otimista (OCC) e orquestra a atribuição de escala ao substituto,
    o agendamento da folga compensatória e a liberação do solicitante.
    """
    stream_solic = f"solicitacao-{solicitacao_id}"
    events_solic, ver_solic = event_store.load_stream(stream_solic)
    if not events_solic:
        raise ResourceNotFoundError("Solicitação de escala não encontrada.")

    solic_agg = SolicitacaoEscalaAggregate(solicitacao_id=solicitacao_id)
    solic_agg.load_from_history(events_solic)

    if solic_agg.status != "PENDENTE":
        raise BusinessRuleError(f"Esta solicitação já foi concluída com status '{solic_agg.status}'.")

    status_norm = (status or "").strip().upper()
    version_to_check = expected_version if expected_version is not None else ver_solic

    if status_norm in ("APROVADA", "APROVADO"):
        if not substituto_id:
            raise UnprocessableDomainError("É obrigatório indicar um substituto homologado para cobrir o plantão.")

        turno = proj_repo.obter_turno_por_id(solic_agg.turno_solicitado_id)
        if not turno:
            raise ResourceNotFoundError("Turno original não encontrado.")

        dt_inicio, dt_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            solic_agg.data_solicitada, turno["horario_inicio"], turno["horario_fim"]
        )

        # 1. Homologar Solicitação no Agregado
        solic_agg.homologar(
            substituto_id=substituto_id,
            data_folga_compensatoria=data_folga_compensatoria,
            aprovado_por_usuario_id=aprovador_usuario_id,
            justificativa=justificativa_supervisor or "Homologado pelo supervisor",
        )

        try:
            event_store.append_to_stream(
                stream_solic,
                solic_agg.get_uncommitted_events(),
                expected_version=version_to_check,
            )
        except OptimisticConcurrencyError as err:
            raise ConflictError(
                "Conflito de concorrência: a solicitação foi modificada por outro supervisor. Recarregue a página."
            ) from err

        for evt in solic_agg.get_uncommitted_events():
            proj_repo.projetar_evento_escala(evt)
        solic_agg.mark_changes_as_committed()

        # 2. Atribuir Plantão ao Substituto no Event Store
        stream_sub = f"escala-{substituto_id}"
        events_sub, ver_sub = event_store.load_stream(stream_sub)
        sub_agg = EscalaColaboradorAggregate(colaborador_id=substituto_id)
        if events_sub:
            sub_agg.load_from_history(events_sub)

        sub_agg.atribuir_escala_diaria(
            data=solic_agg.data_solicitada,
            turno_id=solic_agg.turno_solicitado_id,
            inicio_previsto=dt_inicio.isoformat(),
            fim_previsto=dt_fim.isoformat(),
            tipo_dia=TIPO_DIA_TRABALHO,
            origem_escala="SUBSTITUICAO",
            solicitacao_origem_id=solicitacao_id,
        )

        if data_folga_compensatoria:
            turno_f = proj_repo.obter_turno_por_id(turno_folga_id or solic_agg.turno_solicitado_id)
            f_ini, f_fim = EscalasCalculationEngine.calcular_timestamps_turno(
                data_folga_compensatoria,
                (turno_f["horario_inicio"] if turno_f else "08:00"),
                (turno_f["horario_fim"] if turno_f else "17:00"),
            )
            sub_agg.agendar_folga_compensatoria(
                data=data_folga_compensatoria,
                turno_id=turno_folga_id or solic_agg.turno_solicitado_id,
                inicio_previsto=f_ini.isoformat(),
                fim_previsto=f_fim.isoformat(),
                solicitacao_origem_id=solicitacao_id,
            )

        event_store.append_to_stream(stream_sub, sub_agg.get_uncommitted_events(), expected_version=ver_sub)
        for evt in sub_agg.get_uncommitted_events():
            proj_repo.projetar_evento_escala(evt)
        sub_agg.mark_changes_as_committed()

        # 3. Liberar o Solicitante no Event Store (conceder Folga)
        stream_req = f"escala-{solic_agg.colaborador_id}"
        events_req, ver_req = event_store.load_stream(stream_req)
        req_agg = EscalaColaboradorAggregate(colaborador_id=solic_agg.colaborador_id)
        if events_req:
            req_agg.load_from_history(events_req)

        req_agg.atribuir_escala_diaria(
            data=solic_agg.data_solicitada,
            turno_id=solic_agg.turno_solicitado_id,
            inicio_previsto=dt_inicio.isoformat(),
            fim_previsto=dt_fim.isoformat(),
            tipo_dia=TIPO_DIA_FOLGA_CONCEDIDA,
            origem_escala="PERMUTA_HOMOLOGADA",
            solicitacao_origem_id=solicitacao_id,
        )
        event_store.append_to_stream(stream_req, req_agg.get_uncommitted_events(), expected_version=ver_req)
        for evt in req_agg.get_uncommitted_events():
            proj_repo.projetar_evento_escala(evt)
        req_agg.mark_changes_as_committed()

        return {
            "sucesso": True,
            "solicitacao_id": solicitacao_id,
            "status": "APROVADO",
            "mensagem": "Permuta homologada com sucesso e grade atualizada determinísticamente.",
        }

    elif status_norm in ("RECUSADA", "RECUSADO"):
        solic_agg.recusar(
            aprovado_por_usuario_id=aprovador_usuario_id,
            justificativa=justificativa_supervisor or "Recusado pelo supervisor",
        )
        try:
            event_store.append_to_stream(
                stream_solic,
                solic_agg.get_uncommitted_events(),
                expected_version=version_to_check,
            )
        except OptimisticConcurrencyError as err:
            raise ConflictError(
                "Conflito de concorrência: a solicitação já foi modificada por outro usuário."
            ) from err

        for evt in solic_agg.get_uncommitted_events():
            proj_repo.projetar_evento_escala(evt)
        solic_agg.mark_changes_as_committed()

        return {
            "sucesso": True,
            "solicitacao_id": solicitacao_id,
            "status": "RECUSADO",
            "mensagem": "Solicitação recusada pelo supervisor.",
        }
    else:
        raise BusinessRuleError(f"Ação de homologação inválida: '{status}'. Use 'APROVADA' ou 'RECUSADA'.")


def alocar_plantao_emergencial_dominio(
    colaborador_id: int,
    data: str,
    turno_id: int,
    motivo: str,
    data_folga_compensatoria: Optional[str],
    turno_folga_id: Optional[int],
    proj_repo: EscalasProjectionPort,
    event_store: EventStorePort,
) -> dict:
    """
    Alocação emergencial de plantão para cobrir buraco de quórum ou incidente de rede no ISP.
    Emite PlantaoEmergencialAlocado e agenda folga compensatória determinística.
    """
    turno = proj_repo.obter_turno_por_id(turno_id)
    if not turno:
        raise ResourceNotFoundError("Turno não encontrado.")

    dt_ini, dt_fim = EscalasCalculationEngine.calcular_timestamps_turno(
        data, turno["horario_inicio"], turno["horario_fim"]
    )

    stream_id = f"escala-{colaborador_id}"
    events, ver = event_store.load_stream(stream_id)
    agg = EscalaColaboradorAggregate(colaborador_id=colaborador_id)
    if events:
        agg.load_from_history(events)

    agg.alocar_plantao_emergencial(
        data=data,
        turno_id=turno_id,
        motivo=motivo,
        inicio_previsto=dt_ini.isoformat(),
        fim_previsto=dt_fim.isoformat(),
    )

    if data_folga_compensatoria:
        t_folga = proj_repo.obter_turno_por_id(turno_folga_id or turno_id) or turno
        f_ini, f_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            data_folga_compensatoria,
            t_folga["horario_inicio"],
            t_folga["horario_fim"],
        )
        agg.agendar_folga_compensatoria(
            data=data_folga_compensatoria,
            turno_id=turno_folga_id or turno_id,
            inicio_previsto=f_ini.isoformat(),
            fim_previsto=f_fim.isoformat(),
        )

    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=ver)
    for evt in agg.get_uncommitted_events():
        proj_repo.projetar_evento_escala(evt)
    agg.mark_changes_as_committed()

    return {
        "sucesso": True,
        "colaborador_id": colaborador_id,
        "data": data,
        "turno_id": turno_id,
        "mensagem": "Plantão emergencial alocado com sucesso.",
    }


def invalidar_folga_por_comparecimento_dominio(
    colaborador_id: int,
    data_iso: str,
    novo_nsr: int,
    event_store: EventStorePort,
    proj_repo: EscalasProjectionPort,
) -> None:
    """
    Invalida passivamente folga compensatória quando o colaborador comparece e bate ponto.
    Em conformidade com a Cláusula Pétrea de Coleta Livre (Portaria MTP 671/2021).
    """
    stream_id = f"escala-{colaborador_id}"
    events, current_ver = event_store.load_stream(stream_id)
    agg = EscalaColaboradorAggregate(colaborador_id=colaborador_id)
    if events:
        agg.load_from_history(events)

    agg.invalidar_folga_por_comparecimento(
        data=data_iso,
        nsr=novo_nsr,
        metadata={"origem": "rep_p_punch"},
    )
    uncommitted = agg.get_uncommitted_events()
    if uncommitted:
        event_store.append_to_stream(stream_id, uncommitted, expected_version=current_ver)
        agg.mark_changes_as_committed()
        for evt in uncommitted:
            proj_repo.projetar_evento_escala(evt)


def planejar_escala_colaborador_dominio(
    colaborador_id: int,
    datas: List[str],
    turno_id: int,
    tipo_dia: str,
    user: dict,
    proj_repo: EscalasProjectionPort,
    event_store: EventStorePort,
    colaboradores_repo: Optional[ColaboradoresRepositoryPort] = None,
) -> dict:
    """
    Atribui escala para o colaborador nos dias especificados, emitindo eventos imutáveis
    com controle de concorrência e validação estrita de subordinação (TASK-098 / TASK-106).
    """
    if user.get("role") not in ("admin", "gestor"):
        raise ForbiddenError("Apenas Gestores e Administradores podem planejar escalas.")

    if colaboradores_repo is not None:
        colab = colaboradores_repo.buscar_colaborador_detalhe(colaborador_id)
        if not colab:
            raise ResourceNotFoundError(f"Colaborador ID {colaborador_id} não encontrado.")

        if user.get("role") == "gestor":
            gestor_cid = user.get("colaborador_id") or user.get("id")
            liderados = colaboradores_repo.listar_colaboradores_filtrados(
                role="gestor",
                usuario_colaborador_id=gestor_cid,
            )
            ids_permitidos = {c["id"] for c in liderados}
            if colaborador_id not in ids_permitidos:
                raise ForbiddenError("Gestor só tem permissão para planejar escalas dos colaboradores de sua equipe.")

    turno = proj_repo.obter_turno_por_id(turno_id)
    if not turno:
        raise ResourceNotFoundError("Turno não encontrado.")

    stream_id = f"escala-{colaborador_id}"
    events, ver = event_store.load_stream(stream_id)
    agregado = EscalaColaboradorAggregate(colaborador_id=colaborador_id)
    if events:
        agregado.load_from_history(events)

    for data_str in datas:
        if tipo_dia == "TRABALHO":
            inicio_p = f"{data_str} {turno['horario_inicio']}:00"
            fim_p = f"{data_str} {turno['horario_fim']}:00"
            agregado.atribuir_escala_diaria(
                data=data_str,
                turno_id=turno_id,
                inicio_previsto=inicio_p,
                fim_previsto=fim_p,
                tipo_dia="TRABALHO",
                origem_escala="PLANEJADO_GESTOR",
            )
        else:
            agregado.agendar_folga_compensatoria(
                data=data_str,
                turno_id=turno_id,
                inicio_previsto=f"{data_str} 00:00:00",
                fim_previsto=f"{data_str} 23:59:59",
            )

    uncommitted = agregado.get_uncommitted_events()
    if uncommitted:
        event_store.append_to_stream(stream_id, uncommitted, expected_version=ver)
        agregado.mark_changes_as_committed()
        for ev in uncommitted:
            proj_repo.projetar_evento_escala(ev)

    return {
        "mensagem": f"Escala planejada para {len(datas)} dia(s) com sucesso.",
        "dias_escalados": len(datas),
        "colaborador_id": colaborador_id,
    }



def listar_colaboradores_modalidade_dominio(
    modalidade: Optional[str],
    user: dict,
    conn = None,
) -> dict:
    """Consulta de drilldown de colaboradores por modalidade de escala com status do dia atual (TASK-119)."""
    from datetime import date
    from ..database import get_connection

    hoje = date.today().strftime("%Y-%m-%d")
    weekday = date.today().weekday()
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True

    try:
        c = conn.cursor()
        query = """
            SELECT
                id, nome, matricula, email, cargo, departamento, escala_tipo,
                horario_entrada, horario_saida, jornada_diaria_minutos
            FROM colaboradores
            WHERE status_contratual = 'ATIVO'
        """
        params = []
        if modalidade and modalidade.strip() and modalidade.strip().upper() != "TODAS":
            query += " AND (escala_tipo = ? OR (? = '12x36' AND escala_tipo LIKE '%12x36%') OR (? = '5x2' AND escala_tipo LIKE '%5x2%') OR (? = '6x1' AND escala_tipo LIKE '%6x1%'))"
            mod = modalidade.strip()
            params.extend([mod, mod, mod, mod])

        query += " ORDER BY nome ASC"
        c.execute(query, tuple(params))
        rows = [dict(r) for r in c.fetchall()]

        colabs_res = []
        for r in rows:
            cid = r["id"]
            # 1. Verifica se está de férias aprovadas hoje
            c.execute(
                """
                SELECT 1 FROM solicitacoes_ferias
                WHERE colaborador_id = ? AND status = 'APROVADA'
                  AND ? BETWEEN data_inicio AND data_fim
                LIMIT 1
                """,
                (cid, hoje),
            )
            is_ferias = c.fetchone() is not None

            # 2. Verifica se tem atestado médico abonado hoje
            c.execute(
                """
                SELECT 1 FROM detalhes_atestado da
                JOIN ajustes a ON da.ajuste_id = a.id
                WHERE a.colaborador_id = ? AND a.status = 'APROVADO'
                  AND ? BETWEEN da.data_inicio AND da.data_fim
                LIMIT 1
                """,
                (cid, hoje),
            )
            is_atestado = c.fetchone() is not None

            # 3. Verifica escalas planejadas
            c.execute(
                """
                SELECT tipo_dia FROM escalas_planejadas
                WHERE colaborador_id = ? AND data = ?
                LIMIT 1
                """,
                (cid, hoje),
            )
            escala_row = c.fetchone()

            if is_ferias:
                status_hoje = "FERIAS"
            elif is_atestado:
                status_hoje = "ATESTADO"
            elif escala_row:
                tipo_dia = escala_row["tipo_dia"]
                if tipo_dia in ("DSR_DOMINGO", "FOLGA_COMPENSATORIA", "FOLGA_SABADO_COMPENSADA", "FOLGA_CONCEDIDA", "FOLGA_SEMANAL", "FOLGA_DOMINICAL"):
                    status_hoje = "FOLGA"
                else:
                    status_hoje = "TRABALHANDO"
            else:
                esc = (r.get("escala_tipo") or "5x2").lower()
                if "5x2" in esc:
                    status_hoje = "TRABALHANDO" if weekday < 5 else "FOLGA"
                elif "6x1" in esc:
                    status_hoje = "TRABALHANDO" if weekday < 6 else "FOLGA"
                else:
                    status_hoje = "TRABALHANDO"

            colabs_res.append({
                **r,
                "status_hoje": status_hoje,
            })

        return {
            "modalidade": modalidade or "TODAS",
            "total": len(colabs_res),
            "colaboradores": colabs_res,
        }
    finally:
        if should_close:
            conn.close()
