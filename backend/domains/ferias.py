"""Domínio de Gestão de Férias CLT Arts. 129–145 & Event Sourcing (Sprint 3 — TASK-090)."""
import json
from datetime import date, datetime, timedelta
from typing import List, Optional

from pydantic import BaseModel, Field

from ..core.events import AggregateRoot, DomainEvent, EventStorePort
from ..core.exceptions import BusinessRuleError, ForbiddenError, ResourceNotFoundError
from ..core.ports import FeriasRepositoryPort, EmailSenderPort

_FERIADOS_NACIONAIS_FIXOS = {
    (1, 1),    # Confraternização Universal
    (4, 21),   # Tiradentes
    (5, 1),    # Dia do Trabalhador
    (9, 7),    # Independência do Brasil
    (10, 12),  # Nossa Senhora Aparecida
    (11, 2),   # Finados
    (11, 15),  # Proclamação da República
    (11, 20),  # Consciência Negra
    (12, 25),  # Natal
}


class FeriasSolicitacaoAggregate(AggregateRoot):
    """Agregado Event-Sourced de Solicitação de Férias (stream `ferias-{solicitacao_id}`)."""

    def __init__(self, solicitacao_id: int):
        super().__init__(aggregate_type="ferias", aggregate_id=str(solicitacao_id))
        self.solicitacao_id = int(solicitacao_id)
        self.colaborador_id: Optional[int] = None
        self.periodo_aquisitivo_id: Optional[int] = None
        self.data_inicio: Optional[str] = None
        self.data_fim: Optional[str] = None
        self.dias_solicitados: int = 0
        self.dias_abono: int = 0
        self.status: str = "PENDENTE_GESTOR"

    def solicitar(
        self,
        colaborador_id: int,
        periodo_aquisitivo_id: int,
        data_inicio: str,
        data_fim: str,
        dias_solicitados: int,
        abono_pecuniario: bool,
        dias_abono: int,
        adiantamento_13: bool,
        metadata: Optional[dict] = None,
    ) -> None:
        self.raise_event(
            event_type="FeriasSolicitadas",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "colaborador_id": int(colaborador_id),
                "periodo_aquisitivo_id": int(periodo_aquisitivo_id),
                "data_inicio": data_inicio,
                "data_fim": data_fim,
                "dias_solicitados": int(dias_solicitados),
                "abono_pecuniario": bool(abono_pecuniario),
                "dias_abono": int(dias_abono),
                "adiantamento_13": bool(adiantamento_13),
                "status": "PENDENTE_GESTOR",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def decidir(
        self,
        novo_status: str,
        aprovado_por_usuario_id: int,
        justificativa_decisao: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> None:
        if self.status != "PENDENTE_GESTOR":
            raise BusinessRuleError(f"Solicitação de férias #{self.solicitacao_id} já foi decidida ({self.status}).")
        self.raise_event(
            event_type="FeriasDecididas",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "colaborador_id": self.colaborador_id,
                "periodo_aquisitivo_id": self.periodo_aquisitivo_id,
                "status": novo_status,
                "aprovado_por_usuario_id": int(aprovado_por_usuario_id),
                "justificativa_decisao": justificativa_decisao,
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def cancelar(self, usuario_id: int, metadata: Optional[dict] = None) -> None:
        self.raise_event(
            event_type="FeriasCanceladas",
            payload={
                "solicitacao_id": self.solicitacao_id,
                "usuario_id": int(usuario_id),
                "status": "CANCELADA",
            },
            metadata=metadata or {},
            ocorrido_em=datetime.now(),
        )

    def apply(self, event: DomainEvent) -> None:
        p = event.payload or {}
        if event.event_type == "FeriasSolicitadas":
            self.colaborador_id = p.get("colaborador_id")
            self.periodo_aquisitivo_id = p.get("periodo_aquisitivo_id")
            self.data_inicio = p.get("data_inicio")
            self.data_fim = p.get("data_fim")
            self.dias_solicitados = int(p.get("dias_solicitados") or 0)
            self.dias_abono = int(p.get("dias_abono") or 0)
            self.status = p.get("status", "PENDENTE_GESTOR")
        elif event.event_type in ("FeriasDecididas", "FeriasCanceladas"):
            self.status = p.get("status", self.status)


class SolicitarFeriasRequest(BaseModel):
    colaborador_id: Optional[int] = None
    periodo_aquisitivo_id: Optional[int] = None
    data_inicio: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    data_fim: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    dias_solicitados: Optional[int] = Field(None, ge=1, le=30)
    abono_pecuniario: bool = False
    dias_abono: int = Field(0, ge=0, le=30)
    adiantamento_13: bool = False


class DecidirFeriasRequest(BaseModel):
    acao: str = Field(..., description="APROVAR ou RECUSAR")
    justificativa_decisao: Optional[str] = Field(None, max_length=500)


def _dsr_weekdays_for_escala(escala_tipo: Optional[str]) -> set:
    esc = (escala_tipo or "5x2").strip().upper()
    if esc in ("6X1", "12X36"):
        return {6}
    return {5, 6}


def validar_inicio_clt(data_inicio: date, escala_tipo: Optional[str]) -> None:
    """CLT Art. 134 §3º: bloqueia início nos 2 dias anteriores a feriado ou DSR."""
    dsr_weekdays = _dsr_weekdays_for_escala(escala_tipo)
    for delta in (0, 1, 2):
        alvo = data_inicio + timedelta(days=delta)
        if (alvo.month, alvo.day) in _FERIADOS_NACIONAIS_FIXOS:
            raise BusinessRuleError(
                f"CLT Art. 134 §3º: É vedado o início das férias nos 2 dias que antecedem feriado nacional ({alvo.strftime('%d/%m')})."
            )
        if alvo.weekday() in dsr_weekdays:
            raise BusinessRuleError(
                "CLT Art. 134 §3º: É vedado o início das férias nos 2 dias que antecedem dia de repouso semanal remunerado (DSR)."
            )


def enriquecer_periodo_aquisitivo(periodo: dict, solicitacoes_ativas: Optional[List[dict]] = None, ref_date: Optional[date] = None) -> dict:
    hoje = ref_date or date.today()
    d = dict(periodo)
    direito = int(d.get("dias_direito") or 30)
    gozados = int(d.get("dias_gozados") or 0)
    vendidos = int(d.get("dias_vendidos") or 0)
    reservados_gozo = sum(int(s.get("dias_solicitados") or 0) for s in (solicitacoes_ativas or []) if s.get("status") == "PENDENTE_GESTOR")
    reservados_abono = sum(int(s.get("dias_abono") or 0) for s in (solicitacoes_ativas or []) if s.get("status") == "PENDENTE_GESTOR")

    saldo_efetivo = max(0, direito - gozados - vendidos)
    saldo_disponivel = max(0, saldo_efetivo - reservados_gozo - reservados_abono)

    limite_dt = date.fromisoformat(str(d["data_limite_concessao"])[:10])
    dias_para_limite = (limite_dt - hoje).days

    if saldo_efetivo > 0 and dias_para_limite < 0:
        alerta_nivel = "VENCIDA_DOBRA_CLT"
        alerta_dobro = True
    elif saldo_efetivo > 0 and dias_para_limite <= 30:
        alerta_nivel = "CRITICO_30_DIAS"
        alerta_dobro = True
    elif saldo_efetivo > 0 and dias_para_limite <= 60:
        alerta_nivel = "URGENTE_60_DIAS"
        alerta_dobro = True
    elif saldo_efetivo > 0 and dias_para_limite <= 90:
        alerta_nivel = "MEDIA_URGENCIA_90_DIAS"
        alerta_dobro = False
    else:
        alerta_nivel = "REGULAR"
        alerta_dobro = False

    notificacao_suprimida = (saldo_disponivel == 0 and saldo_efetivo > 0)
    d["saldo_efetivo"] = saldo_efetivo
    d["saldo_disponivel"] = saldo_disponivel
    d["dias_reservados_pendentes"] = reservados_gozo + reservados_abono
    d["dias_para_limite_concessao"] = dias_para_limite
    d["alerta_nivel"] = alerta_nivel
    d["alerta_dobro_clt"] = alerta_dobro
    d["notificacao_suprimida"] = notificacao_suprimida
    return d


def obter_saldo_ferias_dominio(
    colaborador_id: Optional[int],
    user: dict,
    repo: FeriasRepositoryPort,
) -> dict:
    role = user.get("role")
    target_cid = colaborador_id or user.get("colaborador_id")
    if not target_cid:
        raise BusinessRuleError("Identificação do colaborador ausente.")
    if role == "colaborador" and int(user.get("colaborador_id") or -1) != int(target_cid):
        raise ForbiddenError("Você só pode consultar seu próprio saldo de férias.")

    colab = repo.buscar_colaborador_por_id(int(target_cid))
    if not colab:
        raise ResourceNotFoundError(f"Colaborador ID {target_cid} não encontrado.")
    if role == "gestor" and int(target_cid) != int(user.get("colaborador_id") or -1) and colab.get("gestor_id") != user.get("colaborador_id"):
        raise ForbiddenError("Acesso negado a férias de colaborador fora da sua equipe.")

    periodos_raw = repo.garantir_periodo_aquisitivo_atual(int(target_cid), colab.get("data_admissao"))
    sols = repo.listar_solicitacoes_ferias(colaborador_ids=[int(target_cid)])
    periodos = []
    for p in periodos_raw:
        ativos_p = [s for s in sols if int(s["periodo_aquisitivo_id"]) == int(p["id"]) and s["status"] in ("PENDENTE_GESTOR", "APROVADA")]
        periodos.append(enriquecer_periodo_aquisitivo(p, ativos_p))

    return {
        "colaborador": {
            "id": colab["id"],
            "nome": colab["nome"],
            "matricula": colab["matricula"],
            "escala_tipo": colab.get("escala_tipo", "5x2"),
            "data_admissao": colab.get("data_admissao"),
            "status_contratual": colab.get("status_contratual") or "ATIVO",
        },
        "periodos_aquisitivos": periodos,
        "saldo_total_disponivel": sum(p["saldo_disponivel"] for p in periodos),
        "possui_alerta_dobro": any(p["alerta_dobro_clt"] for p in periodos),
    }


def listar_ferias_dominio(
    user: dict,
    repo: FeriasRepositoryPort,
    colaborador_id: Optional[int] = None,
    status: Optional[str] = None,
) -> dict:
    role = user.get("role")
    if role == "colaborador":
        target_ids = [int(user["colaborador_id"])]
    elif role == "gestor":
        liderados = repo.listar_liderados_gestor("gestor", user.get("colaborador_id"))
        equipe_ids = [int(c["id"]) for c in liderados]
        if colaborador_id is not None:
            if int(colaborador_id) not in equipe_ids:
                raise ForbiddenError("Colaborador fora da sua equipe.")
            target_ids = [int(colaborador_id)]
        else:
            target_ids = equipe_ids
    else:
        if colaborador_id is not None:
            target_ids = [int(colaborador_id)]
        else:
            todos = repo.listar_liderados_gestor("admin", None)
            target_ids = [int(c["id"]) for c in todos]

    periodos_consolidados: List[dict] = []
    for cid in target_ids:
        colab = repo.buscar_colaborador_por_id(cid)
        if not colab:
            continue
        p_raw = repo.garantir_periodo_aquisitivo_atual(cid, colab.get("data_admissao"))
        sols_cid = repo.listar_solicitacoes_ferias(colaborador_ids=[cid])
        for p in p_raw:
            ativos_p = [s for s in sols_cid if int(s["periodo_aquisitivo_id"]) == int(p["id"]) and s["status"] in ("PENDENTE_GESTOR", "APROVADA")]
            ep = enriquecer_periodo_aquisitivo(p, ativos_p)
            ep["colaborador_nome"] = colab["nome"]
            ep["colaborador_matricula"] = colab["matricula"]
            ep["departamento"] = colab.get("departamento")
            periodos_consolidados.append(ep)

    solicitacoes = repo.listar_solicitacoes_ferias(colaborador_ids=target_ids, status=status)
    alertas_dobra = [p for p in periodos_consolidados if p["alerta_dobro_clt"]]

    return {
        "periodos_aquisitivos": periodos_consolidados,
        "solicitacoes": solicitacoes,
        "alertas_dobra": alertas_dobra,
        "totais": {
            "solicitacoes_pendentes": sum(1 for s in solicitacoes if s["status"] == "PENDENTE_GESTOR"),
            "aprovadas": sum(1 for s in solicitacoes if s["status"] == "APROVADA"),
            "alertas_dobra_clt": len(alertas_dobra),
        },
    }


def solicitar_ferias_dominio(
    req: SolicitarFeriasRequest,
    user: dict,
    repo: FeriasRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    role = user.get("role")
    target_cid = req.colaborador_id or user.get("colaborador_id")
    if not target_cid:
        raise BusinessRuleError("Identificação do colaborador ausente.")
    if role == "colaborador" and int(user.get("colaborador_id") or -1) != int(target_cid):
        raise ForbiddenError("Você só pode solicitar férias para si mesmo.")

    colab = repo.buscar_colaborador_por_id(int(target_cid))
    if not colab:
        raise ResourceNotFoundError(f"Colaborador ID {target_cid} não encontrado.")
    if (colab.get("status_contratual") or "ATIVO") == "DESLIGADO":
        raise BusinessRuleError("Não é possível agendar férias para colaborador desligado.")
    if role == "gestor" and int(target_cid) != int(user.get("colaborador_id") or -1) and colab.get("gestor_id") != user.get("colaborador_id"):
        raise ForbiddenError("Você só pode lançar férias para membros da sua equipe.")

    dt_inicio = datetime.strptime(req.data_inicio, "%Y-%m-%d").date()
    if req.data_fim:
        dt_fim = datetime.strptime(req.data_fim, "%Y-%m-%d").date()
        dias_gozo = (dt_fim - dt_inicio).days + 1
        if req.dias_solicitados is not None and req.dias_solicitados != dias_gozo:
            raise BusinessRuleError("O intervalo entre data_inicio e data_fim diverge de dias_solicitados.")
    elif req.dias_solicitados is not None:
        dias_gozo = int(req.dias_solicitados)
        dt_fim = dt_inicio + timedelta(days=dias_gozo - 1)
    else:
        raise BusinessRuleError("Informe data_fim ou dias_solicitados para programar as férias.")

    if dt_fim < dt_inicio or dias_gozo <= 0:
        raise BusinessRuleError("A data de término das férias deve ser igual ou posterior à data de início.")

    if dias_gozo < 5:
        raise BusinessRuleError("CLT Art. 134 §1º: Nenhum período de férias pode ser inferior a 5 dias corridos.")

    validar_inicio_clt(dt_inicio, colab.get("escala_tipo"))

    periodos = repo.garantir_periodo_aquisitivo_atual(int(target_cid), colab.get("data_admissao"))
    if req.periodo_aquisitivo_id is not None:
        periodo = next((p for p in periodos if int(p["id"]) == int(req.periodo_aquisitivo_id)), None)
        if not periodo:
            raise ResourceNotFoundError("Período aquisitivo não encontrado para este colaborador.")
    else:
        periodo = next(
            (p for p in periodos if (int(p.get("dias_direito") or 30) - int(p.get("dias_gozados") or 0) - int(p.get("dias_vendidos") or 0)) > 0),
            periodos[0],
        )

    direito = int(periodo.get("dias_direito") or 30)
    max_abono = direito // 3
    if req.abono_pecuniario:
        dias_abono = int(req.dias_abono) if req.dias_abono > 0 else max_abono
        if dias_abono > max_abono:
            raise BusinessRuleError(
                f"CLT Art. 143: A venda de férias (abono pecuniário) é limitada a 1/3 do direito ({max_abono} dias)."
            )
    else:
        if req.dias_abono > 0:
            raise BusinessRuleError("Ative 'abono_pecuniario' para informar dias de venda.")
        dias_abono = 0

    todas_sols = repo.listar_solicitacoes_ferias(colaborador_ids=[int(target_cid)], periodo_aquisitivo_id=int(periodo["id"]))
    ativas = [s for s in todas_sols if s["status"] in ("PENDENTE_GESTOR", "APROVADA")]

    if len(ativas) >= 3:
        raise BusinessRuleError("CLT Art. 134 §1º: Férias só podem ser fracionadas em até 3 períodos por ciclo aquisitivo.")

    for ex in ativas:
        ex_ini = datetime.strptime(ex["data_inicio"], "%Y-%m-%d").date()
        ex_fim = datetime.strptime(ex["data_fim"], "%Y-%m-%d").date()
        if not (dt_fim < ex_ini or dt_inicio > ex_fim):
            raise BusinessRuleError(
                f"Já existe férias programada ou em análise entre {ex_ini.strftime('%d/%m/%Y')} e {ex_fim.strftime('%d/%m/%Y')}."
            )

    ja_consumidos = sum(int(s.get("dias_solicitados") or 0) + int(s.get("dias_abono") or 0) for s in ativas)
    saldo_restante = direito - ja_consumidos
    if (dias_gozo + dias_abono) > saldo_restante:
        raise BusinessRuleError(
            f"Saldo insuficiente no período aquisitivo. Disponível: {saldo_restante} dias; solicitado: {dias_gozo + dias_abono} dias."
        )

    all_gozos = [int(s["dias_solicitados"]) for s in ativas] + [dias_gozo]
    saldo_apos = saldo_restante - (dias_gozo + dias_abono)
    if not any(g >= 14 for g in all_gozos):
        if len(all_gozos) >= 3 or saldo_apos < 14:
            raise BusinessRuleError(
                "CLT Art. 134 §1º: Pelo menos um dos períodos de férias deve ter no mínimo 14 dias corridos."
            )

    pa_info = enriquecer_periodo_aquisitivo(periodo, ativas)
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data_fim_iso = dt_fim.isoformat()

    solicitacao_id = repo.criar_solicitacao_ferias({
        "colaborador_id": int(target_cid),
        "periodo_aquisitivo_id": int(periodo["id"]),
        "data_inicio": dt_inicio.isoformat(),
        "data_fim": data_fim_iso,
        "dias_solicitados": dias_gozo,
        "abono_pecuniario": 1 if req.abono_pecuniario else 0,
        "dias_abono": dias_abono,
        "adiantamento_13": 1 if req.adiantamento_13 else 0,
        "status": "PENDENTE_GESTOR",
        "alerta_dobro_clt": 1 if pa_info["alerta_dobro_clt"] else 0,
        "criado_em": now_iso,
    })

    agg = FeriasSolicitacaoAggregate(solicitacao_id=solicitacao_id)
    agg.solicitar(
        colaborador_id=int(target_cid),
        periodo_aquisitivo_id=int(periodo["id"]),
        data_inicio=dt_inicio.isoformat(),
        data_fim=data_fim_iso,
        dias_solicitados=dias_gozo,
        abono_pecuniario=req.abono_pecuniario,
        dias_abono=dias_abono,
        adiantamento_13=req.adiantamento_13,
        metadata={"usuario_id": user.get("id"), "ip": client_ip},
    )
    event_store.append_to_stream(agg.stream_id, agg.get_uncommitted_events(), expected_version=0)
    agg.mark_changes_as_committed()

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao="FERIAS_SOLICITADA",
        tipo_recurso="solicitacoes_ferias",
        recurso_id=str(solicitacao_id),
        detalhes=json.dumps({
            "colaborador_id": int(target_cid),
            "data_inicio": dt_inicio.isoformat(),
            "data_fim": data_fim_iso,
            "dias_solicitados": dias_gozo,
            "dias_abono": dias_abono,
        }),
        ip_origem=client_ip,
    )

    criada = repo.buscar_solicitacao_ferias(solicitacao_id)
    return {
        "sucesso": True,
        "mensagem": f"Solicitação de férias #{solicitacao_id} registrada com sucesso para aprovação.",
        "solicitacao": criada,
    }


def decidir_ferias_dominio(
    solicitacao_id: int,
    req: DecidirFeriasRequest,
    user: dict,
    repo: FeriasRepositoryPort,
    event_store: EventStorePort,
    client_ip: str = "127.0.0.1",
) -> dict:
    role = user.get("role")
    if role not in ("gestor", "admin"):
        raise ForbiddenError("Apenas gestores e administradores podem aprovar ou recusar férias.")

    acao_norm = (req.acao or "").strip().upper()
    if acao_norm not in ("APROVAR", "RECUSAR"):
        raise BusinessRuleError("Ação inválida. Informe 'APROVAR' ou 'RECUSAR'.")

    sol = repo.buscar_solicitacao_ferias(solicitacao_id)
    if not sol:
        raise ResourceNotFoundError(f"Solicitação de férias #{solicitacao_id} não encontrada.")

    if role == "gestor" and sol.get("gestor_id") != user.get("colaborador_id"):
        raise ForbiddenError("Você não tem alçada sobre férias deste colaborador.")

    if sol["status"] != "PENDENTE_GESTOR":
        raise BusinessRuleError(f"Solicitação de férias #{solicitacao_id} já decidida ({sol['status']}).")

    novo_status = "APROVADA" if acao_norm == "APROVAR" else "RECUSADA"
    stream_id = f"ferias-{solicitacao_id}"
    events, version = event_store.load_stream(stream_id)
    agg = FeriasSolicitacaoAggregate(solicitacao_id=solicitacao_id)
    if events:
        agg.hydrate(events)
    else:
        agg.colaborador_id = int(sol["colaborador_id"])
        agg.periodo_aquisitivo_id = int(sol["periodo_aquisitivo_id"])
        agg.dias_solicitados = int(sol["dias_solicitados"])
        agg.dias_abono = int(sol.get("dias_abono") or 0)
        agg.status = sol["status"]

    agg.decidir(
        novo_status=novo_status,
        aprovado_por_usuario_id=int(user["id"]),
        justificativa_decisao=req.justificativa_decisao,
        metadata={"ip": client_ip},
    )
    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=version)
    agg.mark_changes_as_committed()

    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    atualizada = repo.atualizar_status_solicitacao_ferias(
        solicitacao_id=solicitacao_id,
        status=novo_status,
        aprovado_por_usuario_id=int(user["id"]),
        justificativa_decisao=req.justificativa_decisao,
        decidido_em=now_iso,
    )

    if novo_status == "APROVADA":
        repo.consumir_dias_periodo_aquisitivo(
            periodo_id=int(sol["periodo_aquisitivo_id"]),
            dias_gozados_add=int(sol["dias_solicitados"]),
            dias_vendidos_add=int(sol.get("dias_abono") or 0),
        )
        hoje_iso = date.today().isoformat()
        if str(sol["data_inicio"]) <= hoje_iso <= str(sol["data_fim"]):
            repo.atualizar_status_contratual_colaborador(int(sol["colaborador_id"]), "FERIAS")

    repo.registrar_auditoria_lgpd(
        usuario_id=user.get("id"),
        acao=f"FERIAS_{novo_status}",
        tipo_recurso="solicitacoes_ferias",
        recurso_id=str(solicitacao_id),
        detalhes=json.dumps({"justificativa": req.justificativa_decisao}),
        ip_origem=client_ip,
    )

    return {
        "sucesso": True,
        "status": novo_status,
        "mensagem": f"Solicitação de férias #{solicitacao_id} {novo_status.lower()} com sucesso.",
        "solicitacao": atualizada,
    }


def executar_regua_notificacoes_ferias_dominio(
    email_sender: EmailSenderPort,
    repo: FeriasRepositoryPort,
    ref_date: Optional[date] = None,
) -> dict:
    hoje = ref_date or date.today()
    from ..database import get_connection
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT p.id as periodo_id, p.colaborador_id, p.dias_direito, p.dias_gozados, p.dias_vendidos,
               p.data_limite_concessao, p.status as status_periodo,
               c.nome as colaborador_nome, c.email as colaborador_email, c.gestor_id,
               g.nome as gestor_nome, g.email as gestor_email
        FROM periodos_aquisitivos p
        JOIN colaboradores c ON c.id = p.colaborador_id
        LEFT JOIN colaboradores g ON g.id = c.gestor_id
        WHERE COALESCE(c.status_contratual, 'ATIVO') != 'DESLIGADO'
          AND p.status != 'FINALIZADO';
    """)
    linhas = [dict(r) for r in c.fetchall()]

    total_notificados = 0
    detalhes = []
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for row in linhas:
        periodo_id = row["periodo_id"]
        c.execute(
            "SELECT id, status, dias_solicitados, dias_abono FROM solicitacoes_ferias WHERE periodo_aquisitivo_id = ? AND status IN ('PENDENTE_GESTOR', 'APROVADA');",
            (periodo_id,)
        )
        sols = [dict(r) for r in c.fetchall()]
        enriquecido = enriquecer_periodo_aquisitivo(row, solicitacoes_ativas=sols, ref_date=hoje)

        if enriquecido.get("notificacao_suprimida") or enriquecido.get("saldo_disponivel", 0) <= 0:
            continue

        dias = enriquecido.get("dias_para_limite_concessao", 999)
        marco = None
        if dias <= 30:
            marco = 30
        elif dias <= 60:
            marco = 60
        elif dias <= 90:
            marco = 90

        if marco is None:
            continue

        c.execute(
            "SELECT destinatario_tipo FROM ferias_notificacoes_enviadas WHERE periodo_aquisitivo_id = ? AND marco_dias = ?;",
            (periodo_id, marco)
        )
        enviados = {r["destinatario_tipo"] if isinstance(r, dict) else r[0] for r in c.fetchall()}

        notificado_neste = False
        # Notificar Colaborador
        colab_email = row.get("colaborador_email")
        if "COLABORADOR" not in enviados and colab_email:
            assunto = f"Aviso de Férias: {marco} dias restantes para o limite de concessão"
            msg = f"Olá {row['colaborador_nome']}, você possui {enriquecido['saldo_disponivel']} dias de férias pendentes de agendamento. O prazo limite expira em {str(row['data_limite_concessao'])[:10]}. Acesse a plataforma Kairós para programar seu descanso."
            if email_sender is not None:
                email_sender.enviar_notificacao(
                    destinatario=colab_email,
                    assunto=assunto,
                    mensagem=msg,
                    dados_adicionais={"colaborador_id": row["colaborador_id"], "marco": marco}
                )
            c.execute(
                "INSERT INTO ferias_notificacoes_enviadas (colaborador_id, periodo_aquisitivo_id, marco_dias, destinatario_tipo, destinatario_email, enviado_em) VALUES (?, ?, ?, 'COLABORADOR', ?, ?);",
                (row["colaborador_id"], periodo_id, marco, colab_email, now_iso)
            )
            notificado_neste = True

        # Notificar Gestor
        gestor_email = row.get("gestor_email")
        if "GESTOR" not in enviados and gestor_email:
            assunto = f"Gestão de Férias: Liderado {row['colaborador_nome']} a {marco} dias do limite concessivo"
            msg = f"Atenção Gestor {row.get('gestor_nome') or ''}, seu liderado {row['colaborador_nome']} possui {enriquecido['saldo_disponivel']} dias de férias pendentes antes do limite de dobra CLT ({str(row['data_limite_concessao'])[:10]}). Alinhe a escala da equipe."
            if email_sender is not None:
                email_sender.enviar_notificacao(
                    destinatario=gestor_email,
                    assunto=assunto,
                    mensagem=msg,
                    dados_adicionais={"colaborador_id": row["colaborador_id"], "gestor_id": row.get("gestor_id"), "marco": marco}
                )
            c.execute(
                "INSERT INTO ferias_notificacoes_enviadas (colaborador_id, periodo_aquisitivo_id, marco_dias, destinatario_tipo, destinatario_email, enviado_em) VALUES (?, ?, ?, 'GESTOR', ?, ?);",
                (row["colaborador_id"], periodo_id, marco, gestor_email, now_iso)
            )
            notificado_neste = True

        if notificado_neste:
            total_notificados += 1
            detalhes.append({
                "colaborador_id": row["colaborador_id"],
                "periodo_id": periodo_id,
                "marco_dias": marco,
                "dias_restantes": dias,
            })

    conn.commit()
    conn.close()
    return {
        "sucesso": True,
        "total_notificados": total_notificados,
        "detalhes": detalhes,
    }
