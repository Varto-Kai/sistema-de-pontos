from typing import Optional
from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile, status
from ..core.events import EventStorePort
from ..core.ports import AtestadosRepositoryPort, PtrpRepositoryPort, CltRepositoryPort, FiscalRepositoryPort
from ..domains.clt import apurar_tratamento_mensal, apurar_tratamento_periodo
from ..domains.extrato_espelho import gerar_extrato_pdf, gerar_extrato_xlsx, gerar_extrato_csv
from ..domains.atestados import (
    DecidirAtestadoRequest,
    decidir_atestado_dominio,
    detalhar_atestado_dominio,
    download_anexo_atestado_dominio,
    listar_meus_atestados_dominio,
    submeter_atestado_dominio,
)
from ..domains.ptrp import (
    AjusteRequest,
    DecisaoAjusteRequest,
    AcaoAjusteRequest,
    ReabrirCompetenciaRequest,
    AssinarEspelhoRequest,
    criar_ajuste_dominio,
    listar_ajustes_dominio,
    detalhar_ajuste_dominio,
    processar_decisao_ajuste,
    obter_dashboard_gestor_dominio,
    fechar_competencia_dominio,
    reabrir_competencia_dominio,
    consultar_competencia_dominio,
    assinar_espelho_dominio,
    obter_banco_horas_competencia_dominio,
    obter_banco_horas_setores_dominio,
    obter_desvios_jornada_risco_dominio,
)
from .dependencies import (
    get_atestados_repo,
    get_current_user,
    get_event_store_repo,
    require_role,
    get_ptrp_repo,
    get_clt_repo,
    get_fiscal_repo,
    extract_client_ip,
)

router = APIRouter()


@router.get("/api/tratamento/{colaborador_id}/{mes_ano}")
def get_tratamento_mes(
    colaborador_id: int,
    mes_ano: str,
    user: dict = Depends(get_current_user),
    repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return apurar_tratamento_mensal(
        colaborador_id=colaborador_id,
        mes_ano=mes_ano,
        user=user,
        repo=repo
    )


@router.get("/api/tratamento/{colaborador_id}")
def get_tratamento_periodo(
    colaborador_id: int,
    mes_ano: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    user: dict = Depends(get_current_user),
    repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return apurar_tratamento_periodo(
        colaborador_id=colaborador_id,
        user=user,
        repo=repo,
        mes_ano=mes_ano,
        data_inicio=data_inicio,
        data_fim=data_fim
    )


@router.get("/api/espelho/extrato")
@router.get("/api/espelho/extrato/download")
def download_extrato_espelho(
    colaborador_id: Optional[int] = None,
    mes_ano: Optional[str] = None,
    data_inicio: Optional[str] = None,
    data_fim: Optional[str] = None,
    formato: str = Query("pdf", pattern="^(pdf|xlsx|csv)$"),
    user: dict = Depends(get_current_user),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo),
    fiscal_repo: FiscalRepositoryPort = Depends(get_fiscal_repo)
):
    target_id = colaborador_id or user.get("colaborador_id")
    if not target_id:
        target_id = 1

    dados = apurar_tratamento_periodo(
        colaborador_id=target_id,
        user=user,
        repo=clt_repo,
        mes_ano=mes_ano,
        data_inicio=data_inicio,
        data_fim=data_fim
    )

    colab = clt_repo.buscar_colaborador_por_id(target_id)
    empresa_id = colab.get("empresa_id") or 1 if colab else 1
    empresa = fiscal_repo.buscar_empresa_por_id(empresa_id) or {
        "razao_social": "EMPRESA CONTRATANTE LTDA",
        "cnpj": "00.000.000/0001-00",
        "local_trabalho": "Sede Principal"
    }

    periodo_str = (
        f"{data_inicio}_a_{data_fim}"
        if data_inicio and data_fim
        else (mes_ano or "periodo")
    )
    matricula = dados.get("colaborador", {}).get("matricula", f"ID-{target_id}")
    formato_clean = formato.lower()

    if formato_clean == "pdf":
        pdf_bytes = gerar_extrato_pdf(dados, empresa)
        filename = f"extrato_espelho_{matricula}_{periodo_str}.pdf"
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    elif formato_clean == "xlsx":
        xlsx_bytes = gerar_extrato_xlsx(dados, empresa)
        filename = f"extrato_espelho_{matricula}_{periodo_str}.xlsx"
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    elif formato_clean == "csv":
        csv_str = gerar_extrato_csv(dados, empresa)
        filename = f"extrato_espelho_{matricula}_{periodo_str}.csv"
        return Response(
            content=csv_str.encode("utf-8-sig"),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )



@router.post("/api/ajustes")
def criar_ajuste(
    req: AjusteRequest,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return criar_ajuste_dominio(req=req, user=user, repo=repo)


@router.get("/api/ajustes")
def listar_ajustes(
    colaborador_id: Optional[int] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return listar_ajustes_dominio(colaborador_id=colaborador_id, user=user, repo=repo)


@router.get("/api/ajustes/{ajuste_id}")
def detalhar_ajuste(
    ajuste_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return detalhar_ajuste_dominio(
        ajuste_id=ajuste_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )


@router.post("/api/ajustes/{ajuste_id}/acao")
def responder_ajuste(
    ajuste_id: int,
    req: AcaoAjusteRequest,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao=req.acao,
        justificativa_decisao=req.justificativa or req.motivo,
        user=user,
        repo=repo
    )


@router.post("/api/ajustes/{ajuste_id}/aprovar")
def aprovar_ajuste(
    ajuste_id: int,
    req: Optional[DecisaoAjusteRequest] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    just_decisao = (req.justificativa or req.motivo) if req else None
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao="APROVADO",
        justificativa_decisao=just_decisao,
        user=user,
        repo=repo
    )


@router.post("/api/ajustes/{ajuste_id}/rejeitar")
def rejeitar_ajuste(
    ajuste_id: int,
    req: Optional[DecisaoAjusteRequest] = None,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    just_decisao = (req.justificativa or req.motivo) if req else None
    return processar_decisao_ajuste(
        ajuste_id=ajuste_id,
        acao="REJEITADO",
        justificativa_decisao=just_decisao,
        user=user,
        repo=repo
    )


@router.get("/api/gestor/dashboard-summary")
def get_gestor_dashboard_summary(
    mes_ano: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return obter_dashboard_gestor_dominio(user=user, repo=repo, mes_ano=mes_ano)


@router.get("/api/banco-horas/competencia")
def obter_banco_horas_competencia(
    mes_ano: Optional[str] = Query(None),
    colaborador_id: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo),
):
    """
    Retorna a auditoria mensal retroativa do Banco de Horas com modelo híbrido (TASK-120).
    Meses fechados: snapshot imutável de espelho_mensal.
    Mês aberto: cálculo dinâmico via CalculationEngine.
    """
    return obter_banco_horas_competencia_dominio(
        mes_ano=mes_ano,
        colaborador_id=colaborador_id,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
    )


@router.get("/api/analiticos/desvios-jornada")
def obter_desvios_jornada(
    periodo: str = Query("mensal", pattern="^(semanal|mensal)$"),
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo),
):
    """
    Retorna o painel analítico de desvios de jornada e matriz de risco trabalhista CLT (TASK-122).
    """
    return obter_desvios_jornada_risco_dominio(
        periodo=periodo,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
    )


@router.get("/api/banco-horas/setores")
def obter_banco_horas_setores(
    mes_ano: Optional[str] = Query(None),
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo),
):
    """
    Retorna a visão analítica de Banco de Horas agrupada por departamento/setor (TASK-121).
    """
    return obter_banco_horas_setores_dominio(
        mes_ano=mes_ano,
        user=user,
        repo=repo,
        clt_repo=clt_repo,
    )


@router.post("/api/competencias/{mes_ano}/fechar")
def fechar_competencia(
    mes_ano: str,
    user: dict = Depends(require_role(["admin", "gestor"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    clt_repo: CltRepositoryPort = Depends(get_clt_repo)
):
    return fechar_competencia_dominio(
        mes_ano=mes_ano,
        user=user,
        repo=repo,
        clt_repo=clt_repo
    )


@router.post("/api/competencias/{mes_ano}/reabrir")
def reabrir_competencia(
    mes_ano: str,
    req: Optional[ReabrirCompetenciaRequest] = None,
    user: dict = Depends(require_role(["admin"])),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return reabrir_competencia_dominio(mes_ano=mes_ano, req=req, user=user, repo=repo)


@router.get("/api/competencias/{mes_ano}")
def consultar_competencia(
    mes_ano: str,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo)
):
    return consultar_competencia_dominio(mes_ano=mes_ano, repo=repo)


@router.post("/api/espelho/assinar")
def assinar_espelho(
    req: AssinarEspelhoRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: PtrpRepositoryPort = Depends(get_ptrp_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return assinar_espelho_dominio(
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
        event_store=event_store,
    )


@router.post("/api/atestados", status_code=status.HTTP_201_CREATED)
async def submeter_atestado(
    request: Request,
    data_inicio: str = Form(...),
    data_fim: str = Form(...),
    justificativa: str = Form("Atestado médico apresentado pelo colaborador."),
    colaborador_id: Optional[int] = Form(None),
    horas_abono: int = Form(0),
    cid: Optional[str] = Form(None),
    nome_medico: Optional[str] = Form(None),
    crm_medico: Optional[str] = Form(None),
    arquivo: Optional[UploadFile] = File(None),
    user: dict = Depends(get_current_user),
    repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    file_bytes = await arquivo.read() if arquivo is not None else None
    return submeter_atestado_dominio(
        user=user,
        data_inicio=data_inicio,
        data_fim=data_fim,
        justificativa=justificativa,
        repo=repo,
        event_store=event_store,
        colaborador_id=colaborador_id,
        horas_abono=horas_abono,
        cid=cid,
        nome_medico=nome_medico,
        crm_medico=crm_medico,
        arquivo_bytes=file_bytes,
        arquivo_nome=arquivo.filename if arquivo is not None else None,
        arquivo_mime=arquivo.content_type if arquivo is not None else None,
        client_ip=extract_client_ip(request),
    )


@router.get("/api/atestados/meus")
def listar_meus_atestados(
    user: dict = Depends(get_current_user),
    repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
):
    return listar_meus_atestados_dominio(user=user, repo=repo)


@router.get("/api/atestados/{atestado_id}")
def detalhar_atestado(
    atestado_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
):
    return detalhar_atestado_dominio(
        atestado_id=atestado_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.get("/api/atestados/{atestado_id}/anexo")
def baixar_anexo_atestado(
    atestado_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
):
    content, filename, mime = download_anexo_atestado_dominio(
        atestado_id=atestado_id,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
    return Response(
        content=content,
        media_type=mime,
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post("/api/atestados/{atestado_id}/decidir")
def decidir_atestado(
    atestado_id: int,
    req: DecidirAtestadoRequest,
    request: Request,
    user: dict = Depends(require_role(["gestor", "admin"])),
    repo: AtestadosRepositoryPort = Depends(get_atestados_repo),
    event_store: EventStorePort = Depends(get_event_store_repo),
):
    return decidir_atestado_dominio(
        atestado_id=atestado_id,
        req=req,
        user=user,
        repo=repo,
        event_store=event_store,
        client_ip=extract_client_ip(request),
    )
