from fastapi import APIRouter, Depends, Request, Response
from ..core.ports import IdentidadeRepositoryPort
from ..domains.identidade import (
    LoginRequest,
    ConsentimentoLGPDRequest,
    autenticar_usuario,
    salvar_consentimento_lgpd,
    consultar_trilha_auditoria_lgpd,
    obter_status_sistema,
    obter_empresa_padrao,
    listar_colaboradores_por_rbac,
)
from .dependencies import (
    get_identidade_repo,
    get_current_user,
    require_role,
    extract_client_ip,
)

router = APIRouter()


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
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            max_age=7 * 24 * 3600,
            samesite="lax",
            secure=False
        )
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
def logout(response: Response):
    response.delete_cookie(key="refresh_token")
    return {"sucesso": True, "mensagem": "Sessão encerrada com sucesso."}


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


@router.get("/api/colaboradores")
def get_colaboradores(
    user: dict = Depends(get_current_user),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
):
    return listar_colaboradores_por_rbac(user=user, repo=repo)
