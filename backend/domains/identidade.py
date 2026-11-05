"""
Domínio 5 — Identidade, Autenticação RBAC & Governança LGPD (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de abstrações (`IdentidadeRepositoryPort`) e exceções de domínio (`DomainError`).
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

from ..core.exceptions import (
    UnauthorizedError,
    ForbiddenError,
    RateLimitExceededError,
)
from ..core.ports import IdentidadeRepositoryPort
from ..security import SecurityEngine, RateLimiter, ACCESS_TOKEN_EXPIRE_MINUTES


# ==========================================
# Contratos de Entrada — Domínio 5 (Identidade & LGPD)
# ==========================================
class LoginRequest(BaseModel):
    email: str
    senha: str


class ConsentimentoLGPDRequest(BaseModel):
    versao_termo: str = "1.0-2026"


# ==========================================
# Casos de Uso — Autenticação, RBAC & LGPD
# ==========================================
def validar_sessao_token(
    token: Optional[str],
    repo: IdentidadeRepositoryPort
) -> dict:
    """
    H1 Cenário 1.5 (.specify/spec.md):
    Valida estritamente o token JWT de sessão e recupera o usuário ativo via porta de repositório.
    Lança `UnauthorizedError` (HTTP 401) se o token estiver ausente, inválido ou expirado.
    """
    if not token:
        raise UnauthorizedError(
            "Sessão ausente ou expirada. Realize login novamente para continuar."
        )

    try:
        payload = SecurityEngine.decode_token(token)
        sub_val = payload.get("sub")
        if not sub_val:
            raise UnauthorizedError("Token inválido: ausência de identificador.")
        user_id = int(sub_val)
    except UnauthorizedError:
        raise
    except Exception as e:
        raise UnauthorizedError(f"Token inválido ou expirado: {str(e)}")

    user = repo.buscar_usuario_por_id(user_id)
    if not user:
        raise UnauthorizedError("Usuário não encontrado ou inativo.")

    return dict(user)


def verificar_permissao_rbac(user: dict, allowed_roles: List[str]) -> dict:
    """Verifica se o perfil do usuário autenticado pertence aos papéis autorizados."""
    if user.get("role") not in allowed_roles:
        raise ForbiddenError(
            f"Acesso negado: Perfil '{user.get('role')}' não possui permissão para esta operação. Exigido: {allowed_roles}"
        )
    return user


def autenticar_usuario(
    req: LoginRequest,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Caso de Uso de Autenticação de Usuário com proteção anti-brute-force (RateLimiter)
    e mitigação de timing attack.
    """
    identificador = f"{client_ip}:{req.email.lower().strip()}"

    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise RateLimitExceededError(
            f"Muitas tentativas incorretas. Tente novamente em {restantes} segundos.",
            retry_after=restantes
        )

    user = repo.buscar_usuario_por_email(req.email)

    dummy_hash = "c2FsdF90ZXN0$479c8d5d548325983794b620b72a0f8bfb291d9230ee492ff32822a16d5fb92e"
    target_hash = user["senha_hash"] if user else dummy_hash
    senha_valida = SecurityEngine.verify_password(req.senha, target_hash)

    if not user or not senha_valida:
        bloqueado, segs = RateLimiter.record_failure(identificador)
        if not bloqueado:
            raise RateLimitExceededError(
                f"Limite de 5 tentativas excedido. Acesso temporariamente bloqueado por {segs} segundos.",
                retry_after=segs
            )
        raise UnauthorizedError("Credenciais inválidas: e-mail ou senha incorretos.")

    RateLimiter.reset(identificador)

    user_dict = dict(user)
    token_data = {
        "sub": str(user_dict["id"]),
        "email": user_dict["email"],
        "role": user_dict["role"],
        "colaborador_id": user_dict["colaborador_id"]
    }

    access_token = SecurityEngine.create_access_token(token_data)
    refresh_token = SecurityEngine.create_refresh_token(token_data)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES,
        "usuario": {
            "id": user_dict["id"],
            "email": user_dict["email"],
            "role": user_dict["role"],
            "colaborador_id": user_dict["colaborador_id"],
            "colaborador_nome": user_dict.get("colaborador_nome"),
            "termo_lgpd_aceito": bool(user_dict.get("termo_lgpd_aceito"))
        }
    }


def salvar_consentimento_lgpd(
    req: ConsentimentoLGPDRequest,
    user: dict,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    repo.registrar_consentimento_lgpd(
        usuario_id=user["id"],
        versao_termo=req.versao_termo,
        ip_origem=client_ip,
        aceito_em=now_str
    )
    return {
        "sucesso": True,
        "mensagem": "Consentimento LGPD registrado com sucesso!",
        "versao": req.versao_termo,
        "aceito_em": now_str
    }


def consultar_trilha_auditoria_lgpd(repo: IdentidadeRepositoryPort) -> List[dict]:
    return repo.listar_auditoria_lgpd()


def obter_status_sistema(repo: IdentidadeRepositoryPort) -> dict:
    contadores = repo.obter_contadores_sistema()
    return {
        "status": "online",
        "padrao_legal": "Portaria MTP nº 671/2021 (REP-P e PTRP)",
        "seguranca": "RBAC Estrito & LGPD Compliance Ativos",
        "total_colaboradores": contadores["total_colaboradores"],
        "total_marcacoes": contadores["total_marcacoes"],
        "ajustes_pendentes": contadores["ajustes_pendentes"]
    }


def obter_empresa_padrao(repo: IdentidadeRepositoryPort) -> dict:
    return repo.obter_empresa_padrao()


def listar_colaboradores_por_rbac(user: dict, repo: IdentidadeRepositoryPort) -> List[dict]:
    colaboradores = repo.listar_colaboradores_visiveis(
        role=user["role"],
        colaborador_id=user.get("colaborador_id")
    )
    rows = []
    for r in colaboradores:
        d = dict(r)
        d["cpf_mascarado"] = SecurityEngine.mask_cpf(d["cpf"])
        rows.append(d)
    return rows
