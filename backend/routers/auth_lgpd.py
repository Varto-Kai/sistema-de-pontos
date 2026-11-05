from fastapi import APIRouter, Depends, Request, Response
from ..domains.identidade import (
    LoginRequest,
    ConsentimentoLGPDRequest,
    get_current_user,
    require_role,
    autenticar_usuario,
    salvar_consentimento_lgpd,
    consultar_trilha_auditoria_lgpd,
    obter_status_sistema,
    obter_empresa_padrao,
    listar_colaboradores_por_rbac
)

router = APIRouter()


@router.post("/api/auth/login")
def login(req: LoginRequest, request: Request, response: Response):
    return autenticar_usuario(req, request, response)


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
    user: dict = Depends(get_current_user)
):
    return salvar_consentimento_lgpd(req, request, user)


@router.get("/api/auditoria/lgpd")
def listar_auditoria_lgpd(user: dict = Depends(require_role(["admin"]))):
    return consultar_trilha_auditoria_lgpd()


@router.get("/api/status")
def get_status():
    return obter_status_sistema()


@router.get("/api/empresa")
def get_empresa():
    return obter_empresa_padrao()


@router.get("/api/colaboradores")
def get_colaboradores(user: dict = Depends(get_current_user)):
    return listar_colaboradores_por_rbac(user)

