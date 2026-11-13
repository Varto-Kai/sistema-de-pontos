"""
Controlador HTTP FastAPI para o Módulo de Escalas Operacionais & Troca de Plantões (TASK-085).
Em conformidade com a CLT, Portaria MTP nº 671/2021, ADR-006 (Event Sourcing & CQRS) e AGENTS.md.
"""
from datetime import datetime, date, timedelta
from typing import Optional, List, Any
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from ..core.events import EventStorePort, OptimisticConcurrencyError
from ..core.ports import EscalasProjectionPort, IdentidadeRepositoryPort
from ..domains.escalas import (
    SolicitacaoEscalaAggregate,
    EscalaColaboradorAggregate,
    EscalasCalculationEngine,
    TIPO_DIA_TRABALHO,
    TIPO_DIA_FOLGA_COMPENSATORIA,
    TIPO_DIA_FOLGA_SEMANAL,
    TIPO_DIA_FOLGA_CONCEDIDA,
    TIPO_SOLICITACAO_FOLGA,
    TIPO_SOLICITACAO_PERMUTA,
    TIPO_SOLICITACAO_DISPENSA,
)
from .dependencies import (
    get_current_user,
    require_role,
    get_escalas_projection_repo,
    get_event_store_repo,
    get_identidade_repo,
)

logger = logging.getLogger("kairos.escalas")
router = APIRouter(prefix="/api/escalas", tags=["Escalas e Plantões"])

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


# ==============================================================================
# Modelos Pydantic de Entrada / Saída
# ==============================================================================

class SubmeterSolicitacaoRequest(BaseModel):
    colaborador_id: int
    data_original: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_id: int
    tipo_solicitacao: str = Field("PERMUTA", pattern=r"^(FOLGA|PERMUTA|DISPENSA)$")
    motivo: Optional[str] = None
    antecedencia_horas: Optional[int] = 48


class HomologarSolicitacaoRequest(BaseModel):
    status: str = Field(..., pattern=r"^(APROVADA|RECUSADA)$")
    substituto_id: Optional[int] = None
    data_folga_compensatoria: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_folga_id: Optional[int] = None
    justificativa_supervisor: Optional[str] = None
    expected_version: int = 1


class AlocarEmergenciaRequest(BaseModel):
    colaborador_id: int
    data: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_id: int
    motivo: str = Field(..., min_length=3)
    data_folga_compensatoria: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    turno_folga_id: Optional[int] = None


# ==============================================================================
# Endpoints HTTP
# ==============================================================================

@router.get("/turnos")
def listar_turnos(
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """Lista todos os turnos de trabalho ativos do provedor."""
    empresa_id = user.get("empresa_id")
    return proj_repo.obter_turnos(empresa_id=empresa_id)


@router.get("/textos-legais")
def obter_textos_legais(
    user: dict = Depends(get_current_user),
):
    """Retorna a base de conhecimento de leis (CLT / TST) para renderização de tooltips no frontend."""
    return TEXTOS_LEGAIS


@router.get("/heatmap")
def obter_heatmap_mensal(
    mes_ano: str = Query(..., pattern=r"^\d{4}-\d{2}$", description="Formato YYYY-MM"),
    turno_id: Optional[int] = Query(None, description="Filtro opcional por turno"),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """
    Retorna a matriz diária de alocação de plantões do mês (Heatmap Operacional),
    totalizando colaboradores escalados por turno vs quórum mínimo operacional.
    """
    empresa_id = user.get("empresa_id")
    turnos = proj_repo.obter_turnos(empresa_id=empresa_id)
    turnos_map = {t["id"]: t for t in turnos}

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


@router.get("/substitutos-elegiveis")
def buscar_substitutos_elegiveis(
    colaborador_solicitante_id: int = Query(...),
    data: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    turno_id: int = Query(...),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
):
    """
    Avalia e ranqueia todos os colaboradores ativos como substitutos para a data e turno,
    executando as validações legais estritas (Art. 386 CLT, Lei 10.101/2000, OJ 410 SDI-1 TST, Art. 66 CLT)
    e sugerindo o dia ideal de folga compensatória na mesma semana civil.
    """
    turno = proj_repo.obter_turno_por_id(turno_id)
    if not turno:
        raise HTTPException(status_code=404, detail="Turno não encontrado.")

    inicio_dt, fim_dt = EscalasCalculationEngine.calcular_timestamps_turno(
        data, turno["horario_inicio"], turno["horario_fim"]
    )

    turnos_ativos = proj_repo.obter_turnos(empresa_id=user.get("empresa_id"))
    turnos_meta = {t["id"]: t.get("quorum_minimo", 4) for t in turnos_ativos}

    # Obter todos os colaboradores ativos do time
    role = user.get("role", "colaborador")
    gestor_colab_id = user.get("colaborador_id") if role == "gestor" else None
    todos_colaboradores = identidade_repo.listar_colaboradores_visiveis(role="admin", colaborador_id=None)

    # Janela de análise de escalas: 15 dias antes até 15 dias depois
    dt_alvo = date.fromisoformat(data)
    janela_inicio = (dt_alvo - timedelta(days=15)).isoformat()
    janela_fim = (dt_alvo + timedelta(days=15)).isoformat()

    # Escalas da semana da equipe para cálculo da folga compensatória
    segunda_feira = dt_alvo - timedelta(days=dt_alvo.weekday())
    domingo_semana = segunda_feira + timedelta(days=6)
    escalas_mes = proj_repo.obter_grade_mes(
        mes_ano=data[:7],
        empresa_id=user.get("empresa_id")
    )
    escalas_semana = [
        e for e in escalas_mes
        if segunda_feira.isoformat() <= e.get("data", "") <= domingo_semana.isoformat()
    ]

    candidatos_resultado = []

    for colab in todos_colaboradores:
        colab_id = colab["id"]
        # Não avaliar o próprio solicitante
        if colab_id == colaborador_solicitante_id:
            continue

        # Carregar escalas do candidato na janela
        escalas_candidato = proj_repo.obter_escalas_colaborador(colab_id, janela_inicio, janela_fim)

        # Avaliar elegibilidade via Motor Puro de Cálculo
        elegivel, motivos = EscalasCalculationEngine.validar_candidato_substituto(
            candidato=colab,
            data_alvo=data,
            turno_alvo=turno,
            historico_escalas=escalas_candidato,
        )

        # Sugestão de Folga Compensatória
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

        # Montar explicações legais para os motivos de ineligibilidade
        explicacoes = [TEXTOS_LEGAIS[m] for m in motivos if m in TEXTOS_LEGAIS]

        # Calcular carga do mês para desempate equitativo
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

    # Ordenação: Elegíveis primeiro, com menor número de plantões no mês
    candidatos_resultado.sort(key=lambda c: (not c["elegivel"], c["plantões_no_mes"], c["nome"]))

    return {
        "data": data,
        "turno": turno,
        "total_avaliados": len(candidatos_resultado),
        "total_elegiveis": sum(1 for c in candidatos_resultado if c["elegivel"]),
        "candidatos": candidatos_resultado,
    }


@router.post("/solicitacoes", status_code=status.HTTP_201_CREATED)
def submeter_solicitacao(
    req: SubmeterSolicitacaoRequest,
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    """
    Submete uma solicitação de permuta ou folga operacional.
    Persiste o evento `SolicitacaoEscalaSubmetida` no Event Store e projeta no Read Model.
    """
    # Se for colaborador simples, só pode submeter para si mesmo
    if user.get("role") == "colaborador" and user.get("colaborador_id") != req.colaborador_id:
        raise HTTPException(
            status_code=403,
            detail="Colaboradores só podem abrir solicitações para si mesmos."
        )

    turno = proj_repo.obter_turno_por_id(req.turno_id)
    if not turno:
        raise HTTPException(status_code=404, detail="Turno não encontrado.")

    # Gerar ID sequencial/único para a solicitação
    solic_id = int(datetime.now().strftime("%y%m%d%H%M%S")) + (req.colaborador_id % 100)

    agg = SolicitacaoEscalaAggregate(solicitacao_id=solic_id)
    agg.submeter_solicitacao(
        colaborador_id=req.colaborador_id,
        tipo_solicitacao=req.tipo_solicitacao,
        data_solicitada=req.data_original,
        turno_solicitado_id=req.turno_id,
        motivo=req.motivo or "",
        metadata={"antecedencia_horas": req.antecedencia_horas or 48},
    )

    uncommitted = agg.get_uncommitted_events()
    stream_id = f"solicitacao-{solic_id}"
    event_store.append_to_stream(stream_id, uncommitted, expected_version=0)
    agg.mark_changes_as_committed()

    # Projetar para Read Model (CQRS)
    for evt in uncommitted:
        proj_repo.projetar_evento_escala(evt)

    return {
        "sucesso": True,
        "solicitacao_id": solic_id,
        "status": "PENDENTE",
        "mensagem": "Solicitação submetida com sucesso para avaliação da supervisão.",
    }


@router.get("/solicitacoes")
def listar_solicitacoes(
    colaborador_id: Optional[int] = Query(None),
    status_filtro: Optional[str] = Query(None, alias="status"),
    empresa_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
):
    """Lista as solicitações de escala registradas."""
    # Se colaborador comum, restringe para as próprias solicitações
    cid = colaborador_id
    if user.get("role") == "colaborador":
        cid = user.get("colaborador_id")

    return proj_repo.obter_solicitacoes(
        colaborador_id=cid,
        status=status_filtro,
        empresa_id=empresa_id,
    )


@router.post("/solicitacoes/{solicitacao_id}/homologar")
def homologar_solicitacao(
    solicitacao_id: int,
    req: HomologarSolicitacaoRequest,
    user: dict = Depends(require_role(["gestor", "rh", "admin"])),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
    identidade_repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
):
    """
    Homologação ou Recusa de solicitação pelo supervisor em 1 clique.
    Aplica Concorrência Otimista (OCC): se a versão divergir, retorna HTTP 409 Conflict.
    Ao aprovar, reescala o substituto, agenda folga compensatória e libera o solicitante.
    """
    stream_solic = f"solicitacao-{solicitacao_id}"
    events_solic, ver_solic = event_store.load_stream(stream_solic)
    if not events_solic:
        raise HTTPException(status_code=404, detail="Solicitação de escala não encontrada.")

    solic_agg = SolicitacaoEscalaAggregate(solicitacao_id=solicitacao_id)
    solic_agg.load_from_history(events_solic)

    if solic_agg.status != "PENDENTE":
        raise HTTPException(
            status_code=400,
            detail=f"Esta solicitação já foi concluída com status '{solic_agg.status}'."
        )

    if req.status == "APROVADA":
        if not req.substituto_id:
            raise HTTPException(
                status_code=422,
                detail="É obrigatório indicar um substituto homologado para cobrir o plantão."
            )

        # Validar turno
        turno = proj_repo.obter_turno_por_id(solic_agg.turno_solicitado_id)
        if not turno:
            raise HTTPException(status_code=404, detail="Turno original não encontrado.")

        dt_inicio, dt_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            solic_agg.data_solicitada, turno["horario_inicio"], turno["horario_fim"]
        )

        # 1. Homologar Solicitação
        solic_agg.homologar(
            substituto_id=req.substituto_id,
            data_folga_compensatoria=req.data_folga_compensatoria,
            aprovado_por_usuario_id=user["id"],
            justificativa=req.justificativa_supervisor or "Homologado pelo supervisor",
        )

        try:
            event_store.append_to_stream(
                stream_solic,
                solic_agg.get_uncommitted_events(),
                expected_version=req.expected_version
            )
        except OptimisticConcurrencyError as err:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Conflito de concorrência: a solicitação foi modificada por outro supervisor. Recarregue a página."
            ) from err

        for evt in solic_agg.get_uncommitted_events():
            proj_repo.projetar_evento_escala(evt)
        solic_agg.mark_changes_as_committed()

        # 2. Atribuir Plantão ao Substituto no Event Store
        stream_sub = f"escala-{req.substituto_id}"
        events_sub, ver_sub = event_store.load_stream(stream_sub)
        sub_agg = EscalaColaboradorAggregate(colaborador_id=req.substituto_id)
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

        # Se houver folga compensatória agendada para o substituto
        if req.data_folga_compensatoria:
            turno_f = proj_repo.obter_turno_por_id(req.turno_folga_id or solic_agg.turno_solicitado_id)
            f_ini, f_fim = EscalasCalculationEngine.calcular_timestamps_turno(
                req.data_folga_compensatoria,
                (turno_f["horario_inicio"] if turno_f else "08:00"),
                (turno_f["horario_fim"] if turno_f else "17:00")
            )
            sub_agg.agendar_folga_compensatoria(
                data=req.data_folga_compensatoria,
                turno_id=req.turno_folga_id or solic_agg.turno_solicitado_id,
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

    else:
        # RECUSADA
        solic_agg.recusar(
            aprovado_por_usuario_id=user["id"],
            justificativa=req.justificativa_supervisor or "Recusado pelo supervisor",
        )
        try:
            event_store.append_to_stream(
                stream_solic,
                solic_agg.get_uncommitted_events(),
                expected_version=req.expected_version
            )
        except OptimisticConcurrencyError as err:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Conflito de concorrência: a solicitação já foi modificada por outro usuário."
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


@router.post("/emergencia/alocar")
def alocar_plantao_emergencial(
    req: AlocarEmergenciaRequest,
    user: dict = Depends(require_role(["gestor", "rh", "admin"])),
    proj_repo: EscalasProjectionPort = Depends(get_escalas_projection_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    """
    Alocação emergencial de plantão para cobrir buraco de quórum ou incidente de rede no ISP.
    Emite `PlantaoEmergencialAlocado` e agenda folga compensatória determinística.
    """
    turno = proj_repo.obter_turno_por_id(req.turno_id)
    if not turno:
        raise HTTPException(status_code=404, detail="Turno não encontrado.")

    dt_ini, dt_fim = EscalasCalculationEngine.calcular_timestamps_turno(
        req.data, turno["horario_inicio"], turno["horario_fim"]
    )

    stream_id = f"escala-{req.colaborador_id}"
    events, ver = event_store.load_stream(stream_id)
    agg = EscalaColaboradorAggregate(colaborador_id=req.colaborador_id)
    if events:
        agg.load_from_history(events)

    agg.alocar_plantao_emergencial(
        data=req.data,
        turno_id=req.turno_id,
        motivo=req.motivo,
        inicio_previsto=dt_ini.isoformat(),
        fim_previsto=dt_fim.isoformat(),
    )

    if req.data_folga_compensatoria:
        f_ini, f_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            req.data_folga_compensatoria,
            turno["horario_inicio"],
            turno["horario_fim"]
        )
        agg.agendar_folga_compensatoria(
            data=req.data_folga_compensatoria,
            turno_id=req.turno_folga_id or req.turno_id,
            inicio_previsto=f_ini.isoformat(),
            fim_previsto=f_fim.isoformat(),
        )

    event_store.append_to_stream(stream_id, agg.get_uncommitted_events(), expected_version=ver)
    for evt in agg.get_uncommitted_events():
        proj_repo.projetar_evento_escala(evt)
    agg.mark_changes_as_committed()

    return {
        "sucesso": True,
        "colaborador_id": req.colaborador_id,
        "data": req.data,
        "turno_id": req.turno_id,
        "mensagem": "Plantão emergencial alocado com sucesso.",
    }
