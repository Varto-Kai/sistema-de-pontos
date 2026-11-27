from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, Header, Query, Request, Response
from ..core.ports import IdentidadeRepositoryPort, EmailSenderPort
from ..security import REFRESH_TOKEN_EXPIRE_DAYS, is_production_env
from ..domains.identidade import (
    LoginRequest,
    ConsentimentoLGPDRequest,
    CriarConviteRequest,
    ConcluirOnboardingRequest,
    AutosservicoReenvioRequest,
    ConvitesLoteRequest,
    AlterarRoleRequest,
    SolicitarRecuperacaoSenhaRequest,
    RedefinirSenhaRequest,
    autenticar_usuario,
    renovar_sessao_token,
    encerrar_sessao_usuario,
    solicitar_recuperacao_senha,
    validar_token_recuperacao_senha,
    redefinir_senha_com_token,
    salvar_consentimento_lgpd,
    consultar_trilha_auditoria_lgpd,
    obter_status_sistema,
    obter_empresa_padrao,
    solicitar_criacao_convite,
    validar_token_convite,
    concluir_onboarding_convite,
    autosservico_reenvio_convite,
    reenviar_convite,
    alterar_role_usuario,
    inativar_conta_usuario,
    criar_lote_convites,
    processar_envio_lote_convites,
    consultar_status_lote_convites,
    obter_estado_governanca_iam,
)
from .dependencies import (
    get_identidade_repo,
    get_email_sender,
    get_current_user,
    require_role,
    extract_client_ip,
)

router = APIRouter()


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
        samesite="lax",
        secure=is_production_env(),
        path="/api/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key="refresh_token",
        path="/api/auth",
        httponly=True,
        samesite="lax",
        secure=is_production_env(),
    )


@router.post("/api/auth/login")
def login(
    req: LoginRequest,
    request: Request,
    response: Response,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    resultado = autenticar_usuario(
        req=req,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
    refresh_token = resultado.pop("refresh_token", None)
    if refresh_token:
        _set_refresh_cookie(response, refresh_token)
    return resultado


@router.post("/api/auth/refresh")
def refresh_session(
    request: Request,
    response: Response,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    refresh_token = request.cookies.get("refresh_token")
    resultado = renovar_sessao_token(refresh_token=refresh_token, repo=repo)
    novo_refresh = resultado.pop("refresh_token", None)
    if novo_refresh:
        _set_refresh_cookie(response, novo_refresh)
    return resultado


@router.get("/api/auth/me")
def get_me(user: dict = Depends(get_current_user)):
    return {
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "colaborador_id": user["colaborador_id"],
        "colaborador_nome": user["colaborador_nome"],
        "termo_lgpd_aceito": bool(user["termo_lgpd_aceito"])
    }


@router.post("/api/auth/logout")
def logout(
    request: Request,
    response: Response,
    authorization: Optional[str] = Header(None),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    access_token = None
    if authorization and authorization.startswith("Bearer "):
        access_token = authorization.split(" ", 1)[1].strip()
    elif "access_token" in request.cookies:
        access_token = request.cookies.get("access_token")
    refresh_token = request.cookies.get("refresh_token")

    resultado = encerrar_sessao_usuario(
        access_token=access_token,
        refresh_token=refresh_token,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
    _clear_refresh_cookie(response)
    return resultado


@router.post("/api/auth/forgot-password")
def forgot_password(
    req: SolicitarRecuperacaoSenhaRequest,
    request: Request,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender)
):
    return solicitar_recuperacao_senha(
        email=req.email,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request),
    )


@router.get("/api/auth/reset-password/validate")
def validate_reset_password_token(
    request: Request,
    token: str = Query(""),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    dados = validar_token_recuperacao_senha(
        raw_token=token,
        repo=repo,
        client_ip=extract_client_ip(request),
    )
    return {
        "valido": True,
        "email": dados["email"],
        "expira_em": dados["expira_em"],
    }


@router.post("/api/auth/reset-password")
def reset_password(
    req: RedefinirSenhaRequest,
    request: Request,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return redefinir_senha_com_token(
        req=req,
        repo=repo,
        client_ip=extract_client_ip(request),
    )


@router.post("/api/lgpd/consentimento")
def registrar_consentimento_lgpd(
    req: ConsentimentoLGPDRequest,
    request: Request,
    user: dict = Depends(get_current_user),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return salvar_consentimento_lgpd(
        req=req,
        user=user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/auditoria/lgpd")
def listar_auditoria_lgpd(
    user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return consultar_trilha_auditoria_lgpd(repo=repo)


@router.get("/api/status")
def get_status(repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)):
    return obter_status_sistema(repo=repo)


@router.get("/api/empresa")
def get_empresa(repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)):
    return obter_empresa_padrao(repo=repo)


# ==========================================
# Rotas Públicas — Onboarding & Auto-Serviço de Convites
# ==========================================
@router.get("/api/auth/invites/validate")
def validate_invite_token(
    request: Request,
    token: str = Query(""),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return validar_token_convite(
        raw_token=token,
        repo=repo,
        client_ip=extract_client_ip(request)
    )


@router.post("/api/auth/invites/complete")
def complete_onboarding(
    req: ConcluirOnboardingRequest,
    request: Request,
    response: Response,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    resultado = concluir_onboarding_convite(
        req=req,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
    refresh_token = resultado.pop("refresh_token", None)
    if refresh_token:
        _set_refresh_cookie(response, refresh_token)
    return resultado


@router.post("/api/auth/invites/resend-self")
def resend_invite_self(
    req: AutosservicoReenvioRequest,
    request: Request,
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender)
):
    return autosservico_reenvio_convite(
        email=req.email,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request)
    )


# ==========================================
# Rotas Administrativas — Gestão de Convites, Lotes & Governança Multi-Admin
# ==========================================
@router.post("/api/auth/invites", status_code=201)
def create_invite(
    req: CriarConviteRequest,
    request: Request,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender)
):
    return solicitar_criacao_convite(
        req=req,
        admin_user=admin_user,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/auth/invites")
def list_invites(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return repo.listar_convites(status=status, limit=limit, offset=offset)


@router.post("/api/auth/invites/bulk", status_code=202)
def create_bulk_invites(
    req: ConvitesLoteRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender)
):
    lote_meta, tarefas = criar_lote_convites(
        colaborador_ids=req.colaborador_ids,
        admin_user_id=admin_user["id"],
        repo=repo
    )
    background_tasks.add_task(
        processar_envio_lote_convites,
        lote_id=lote_meta["id"],
        tarefas_envio=tarefas,
        repo=get_identidade_repo(),
        email_sender=email_sender,
        admin_user_id=admin_user["id"],
        client_ip=extract_client_ip(request)
    )
    return {
        "batch_id": lote_meta["id"],
        "total": lote_meta["total"],
        "status": lote_meta["status"]
    }


@router.get("/api/auth/invites/bulk/{batch_id}")
def get_bulk_invite_status(
    batch_id: str,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return consultar_status_lote_convites(lote_id=batch_id, repo=repo)


@router.post("/api/auth/invites/{invite_id}/resend")
def resend_invite_admin(
    invite_id: int,
    request: Request,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo),
    email_sender: EmailSenderPort = Depends(get_email_sender)
):
    return reenviar_convite(
        convite_id=invite_id,
        admin_user=admin_user,
        repo=repo,
        email_sender=email_sender,
        client_ip=extract_client_ip(request)
    )


@router.get("/api/auth/governance")
def get_governance_state(
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return obter_estado_governanca_iam(repo=repo)


@router.get("/api/auth/users")
def list_users_admin(
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return repo.listar_usuarios()


@router.patch("/api/auth/users/{user_id}/role")
def change_user_role(
    user_id: int,
    req: AlterarRoleRequest,
    request: Request,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return alterar_role_usuario(
        user_id_alvo=user_id,
        nova_role=req.target_role,
        admin_user=admin_user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )


@router.delete("/api/auth/users/{user_id}")
def deactivate_user_account(
    user_id: int,
    request: Request,
    admin_user: dict = Depends(require_role(["admin"])),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return inativar_conta_usuario(
        user_id_alvo=user_id,
        admin_user=admin_user,
        repo=repo,
        client_ip=extract_client_ip(request)
    )
