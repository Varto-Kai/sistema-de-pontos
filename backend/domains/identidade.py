"""
Domínio 5 — Identidade, Autenticação RBAC, Provisionamento por Convites & Governança Multi-Admin (Camada Use Cases).

100% isolado de frameworks web (FastAPI) e drivers de banco de dados (SQLAlchemy/PostgreSQL).
Depende exclusivamente de abstrações (`IdentidadeRepositoryPort`, `EmailSenderPort`) e exceções de domínio (`DomainError`).
"""
import os
import re
import uuid
import json
import hashlib
import secrets
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Tuple
from pydantic import BaseModel

from ..core.exceptions import (
    BusinessRuleError,
    UnauthorizedError,
    ForbiddenError,
    ResourceNotFoundError,
    ConflictError,
    RateLimitExceededError,
    ConviteInvalidoError,
    ConviteExpiradoError,
    MultiAdminViolationError,
)
from ..core.ports import IdentidadeRepositoryPort, EmailSenderPort
from ..security import SecurityEngine, RateLimiter, ACCESS_TOKEN_EXPIRE_MINUTES

logger = logging.getLogger("kairos.identidade")

# ==========================================
# Constantes de Governança e TTL de Convites
# ==========================================
INVITE_TTL_HOURS = {
    "admin": 24,
    "gestor": 48,
    "colaborador": 168,  # 7 dias
}
RESEND_COOLDOWN_SECONDS = 15 * 60  # 15 minutos
PASSWORD_RESET_TTL_MINUTES = 60
VALID_ROLES = ("admin", "gestor", "colaborador")


# ==========================================
# Contratos de Entrada — Domínio 5 (Identidade & LGPD)
# ==========================================
class LoginRequest(BaseModel):
    email: str
    senha: str


class ConsentimentoLGPDRequest(BaseModel):
    versao_termo: str = "1.0-2026"


class CriarConviteRequest(BaseModel):
    email: Optional[str] = None
    role: str = "colaborador"
    colaborador_id: Optional[int] = None


class ConcluirOnboardingRequest(BaseModel):
    token: str
    senha: str
    confirmacao_senha: str
    termo_lgpd_versao: str = "1.0-2026"


class AutosservicoReenvioRequest(BaseModel):
    email: str


class ConvitesLoteRequest(BaseModel):
    colaborador_ids: List[int]


class AlterarRoleRequest(BaseModel):
    nova_role: Optional[str] = None
    role: Optional[str] = None

    @property
    def target_role(self) -> str:
        return (self.nova_role or self.role or "").strip()


class SolicitarRecuperacaoSenhaRequest(BaseModel):
    email: str


class RedefinirSenhaRequest(BaseModel):
    token: str
    senha: str
    confirmacao_senha: str


# ==========================================
# Utilitários Puros de Criptografia e Senha
# ==========================================
def obter_url_base_frontend() -> str:
    return os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")


def gerar_par_token_convite() -> Tuple[str, str]:
    """Gera token URL-safe de 32 bytes (256 bits de entropia) e seu hash SHA-256."""
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    return raw_token, token_hash


def calcular_hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


def validar_forca_senha(senha: str, confirmacao_senha: str) -> None:
    """
    Valida os requisitos mínimos de entropia e complexidade para senhas corporativas:
    - Mínimo de 8 caracteres
    - Pelo menos 1 letra maiúscula
    - Pelo menos 1 letra minúscula
    - Pelo menos 1 dígito numérico
    - Igualdade entre senha e confirmação
    """
    if not senha or len(senha) < 8:
        raise BusinessRuleError("A senha deve possuir no mínimo 8 caracteres.")
    if senha != confirmacao_senha:
        raise BusinessRuleError("A senha e a confirmação de senha não coincidem.")
    if not re.search(r"[A-Z]", senha):
        raise BusinessRuleError("A senha deve conter pelo menos uma letra maiúscula.")
    if not re.search(r"[a-z]", senha):
        raise BusinessRuleError("A senha deve conter pelo menos uma letra minúscula.")
    if not re.search(r"\d", senha):
        raise BusinessRuleError("A senha deve conter pelo menos um número.")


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
        if payload.get("type") != "access":
            raise UnauthorizedError("Token inválido para acesso à API.")
        sub_val = payload.get("sub")
        if not sub_val:
            raise UnauthorizedError("Token inválido: ausência de identificador.")
        user_id = int(sub_val)
    except UnauthorizedError:
        raise
    except Exception as e:
        raise UnauthorizedError(f"Token inválido ou expirado: {str(e)}")

    user = repo.buscar_usuario_por_id(user_id)
    if not user or not user.get("ativo", 1):
        raise UnauthorizedError("Usuário não encontrado ou inativo.")

    token_tv = payload.get("tv")
    user_tv = user.get("token_version")
    if token_tv is not None and user_tv is not None and int(token_tv) != int(user_tv):
        raise UnauthorizedError("Sessão revogada. Realize login novamente.")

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
        "colaborador_id": user_dict["colaborador_id"],
        "tv": int(user_dict.get("token_version") or 1),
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


def renovar_sessao_token(
    refresh_token: Optional[str],
    repo: IdentidadeRepositoryPort
) -> dict:
    """
    Valida o cookie `refresh_token`, verifica `token_version` no banco e emite
    um novo par `access_token` + `refresh_token` rotacionado.
    """
    if not refresh_token:
        raise UnauthorizedError("Sessão expirada ou ausente. Realize login novamente.")

    try:
        payload = SecurityEngine.decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Token de renovação inválido.")
        sub_val = payload.get("sub")
        if not sub_val:
            raise UnauthorizedError("Token de renovação inválido: ausência de identificador.")
        user_id = int(sub_val)
    except UnauthorizedError:
        raise
    except Exception as e:
        raise UnauthorizedError(f"Sessão expirada ou inválida: {str(e)}")

    user = repo.buscar_usuario_por_id(user_id)
    if not user or not user.get("ativo", 1):
        raise UnauthorizedError("Usuário não encontrado ou inativo.")

    token_tv = payload.get("tv")
    user_tv = int(user.get("token_version") or 1)
    if token_tv is None or int(token_tv) != user_tv:
        raise UnauthorizedError("Sessão revogada. Realize login novamente.")

    user_dict = dict(user)
    token_data = {
        "sub": str(user_dict["id"]),
        "email": user_dict["email"],
        "role": user_dict["role"],
        "colaborador_id": user_dict.get("colaborador_id"),
        "tv": user_tv,
    }

    access_token = SecurityEngine.create_access_token(token_data)
    novo_refresh_token = SecurityEngine.create_refresh_token(token_data)

    return {
        "access_token": access_token,
        "refresh_token": novo_refresh_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES,
        "usuario": {
            "id": user_dict["id"],
            "email": user_dict["email"],
            "role": user_dict["role"],
            "colaborador_id": user_dict.get("colaborador_id"),
            "colaborador_nome": user_dict.get("colaborador_nome"),
            "termo_lgpd_aceito": bool(user_dict.get("termo_lgpd_aceito"))
        }
    }


def encerrar_sessao_usuario(
    access_token: Optional[str],
    refresh_token: Optional[str],
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Revoga todas as sessões ativas do usuário incrementando `token_version` no banco.
    Mantém idempotência (retorna sucesso mesmo se chamado sem credenciais).
    """
    payload_valido = None
    for candidate, expected_type in ((access_token, "access"), (refresh_token, "refresh")):
        if not candidate:
            continue
        try:
            decoded = SecurityEngine.decode_token(candidate)
            if decoded.get("type") == expected_type and decoded.get("sub"):
                payload_valido = decoded
                break
        except Exception:
            continue

    if payload_valido:
        try:
            user_id = int(payload_valido["sub"])
            user = repo.buscar_usuario_por_id(user_id)
            if user:
                token_tv = payload_valido.get("tv")
                user_tv = int(user.get("token_version") or 1)
                if token_tv is None or int(token_tv) == user_tv:
                    nova_tv = repo.incrementar_token_version(user_id)
                    repo.registrar_auditoria_lgpd(
                        usuario_id=user_id,
                        acao="LOGOUT_SESSAO",
                        tipo_recurso="usuarios",
                        recurso_id=str(user_id),
                        detalhes=json.dumps({"token_version": nova_tv}),
                        ip_origem=client_ip,
                    )
        except Exception:
            pass

    return {"sucesso": True, "mensagem": "Sessão encerrada com sucesso."}


def solicitar_recuperacao_senha(
    email: str,
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Emite token de uso único para redefinição de senha com resposta cega anti-enumeração.
    """
    identificador = f"pwd_reset_req:{client_ip}"
    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise RateLimitExceededError(
            f"Limite de solicitações excedido. Aguarde {restantes} segundos.",
            retry_after=restantes
        )
    RateLimiter.record_failure(identificador)

    blind_msg = "Se o e-mail informado estiver cadastrado e ativo, enviaremos um link de redefinição de senha."
    if not email or "@" not in email:
        return {"sucesso": True, "mensagem": blind_msg}

    email_norm = email.strip().lower()
    user = repo.buscar_usuario_por_email(email_norm)
    if not user or not user.get("ativo", 1):
        return {"sucesso": True, "mensagem": blind_msg}

    repo.revogar_tokens_recuperacao_usuario(user["id"])

    raw_token, token_hash = gerar_par_token_convite()
    now_utc = datetime.now(timezone.utc)
    expira_utc = now_utc + timedelta(minutes=PASSWORD_RESET_TTL_MINUTES)

    token_id = repo.criar_token_recuperacao_senha({
        "usuario_id": user["id"],
        "email": email_norm,
        "token_hash": token_hash,
        "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revogado": 0,
        "ip_solicitacao": client_ip,
    })

    link = f"{obter_url_base_frontend()}/redefinir-senha?token={raw_token}"
    nome = user.get("colaborador_nome") or email_norm.split("@")[0].title()
    email_sender.enviar_notificacao(
        destinatario=email_norm,
        assunto="Kairós — Redefinição de Senha",
        mensagem=(
            f"Olá, {nome}. Acesse o link a seguir para redefinir sua senha "
            f"(válido por {PASSWORD_RESET_TTL_MINUTES} minutos): {link}"
        ),
        dados_adicionais={
            "tipo": "password_reset",
            "link_redefinicao": link,
            "token": raw_token,
            "expira_em_minutos": PASSWORD_RESET_TTL_MINUTES,
        },
    )

    repo.registrar_auditoria_lgpd(
        usuario_id=user["id"],
        acao="SOLICITACAO_RESET_SENHA",
        tipo_recurso="tokens_recuperacao_senha",
        recurso_id=str(token_id),
        detalhes=json.dumps({"email": email_norm}),
        ip_origem=client_ip,
    )

    return {"sucesso": True, "mensagem": blind_msg}


def validar_token_recuperacao_senha(
    raw_token: Optional[str],
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    identificador = f"pwd_reset_val:{client_ip}"
    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise RateLimitExceededError(
            f"Muitas tentativas de validação. Aguarde {restantes} segundos.",
            retry_after=restantes
        )

    if not raw_token or not raw_token.strip():
        RateLimiter.record_failure(identificador)
        raise ConviteInvalidoError("Link de redefinição ausente ou inválido.")

    token_hash = calcular_hash_token(raw_token)
    rec = repo.buscar_token_recuperacao_por_hash(token_hash)

    if not rec:
        permit, segs = RateLimiter.record_failure(identificador)
        if not permit:
            raise RateLimitExceededError(
                f"Limite de tentativas excedido. Aguarde {segs} segundos.",
                retry_after=segs
            )
        raise ConviteInvalidoError("Link de redefinição inválido ou inexistente.")

    if rec.get("usado_em"):
        raise ConviteInvalidoError("Este link de redefinição já foi utilizado.")

    if rec.get("revogado"):
        raise ConviteInvalidoError("Este link foi substituído por uma solicitação mais recente.")

    now_utc = datetime.now(timezone.utc)
    expira_dt = _parse_iso_utc(rec["expira_em"])
    if now_utc >= expira_dt:
        raise ConviteExpiradoError(
            email=rec["email"],
            mensagem="Este link de redefinição expirou. Solicite um novo link."
        )

    user = repo.buscar_usuario_por_id(rec["usuario_id"])
    if not user or not user.get("ativo", 1):
        raise ConviteInvalidoError("Conta de usuário inativa ou indisponível.")

    return {
        "valido": True,
        "token_id": rec["id"],
        "usuario_id": rec["usuario_id"],
        "email": rec["email"],
        "expira_em": rec["expira_em"],
    }


def redefinir_senha_com_token(
    req: RedefinirSenhaRequest,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    dados = validar_token_recuperacao_senha(req.token, repo, client_ip=client_ip)
    validar_forca_senha(req.senha, req.confirmacao_senha)

    senha_hash = SecurityEngine.hash_password(req.senha)
    nova_tv = repo.atualizar_senha_e_revogar_sessoes(dados["usuario_id"], senha_hash)

    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    repo.marcar_token_recuperacao_usado(dados["token_id"], usado_em=now_utc_str)
    RateLimiter.reset(f"{client_ip}:{dados['email'].lower().strip()}")

    repo.registrar_auditoria_lgpd(
        usuario_id=dados["usuario_id"],
        acao="REDEFINICAO_SENHA_CONCLUIDA",
        tipo_recurso="usuarios",
        recurso_id=str(dados["usuario_id"]),
        detalhes=json.dumps({
            "token_id": dados["token_id"],
            "email": dados["email"],
            "token_version": nova_tv,
        }),
        ip_origem=client_ip,
    )

    return {
        "sucesso": True,
        "mensagem": "Senha redefinida com sucesso. Faça login com sua nova senha.",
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


# ==========================================
# Casos de Uso — Provisionamento, Convites & Governança Multi-Admin
# ==========================================
def provisionar_admin_day_zero(
    initial_email: Optional[str],
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort
) -> Optional[dict]:
    """
    Bootstrapping idempotente de Day-0:
    Se a base possui 0 usuários ativos e 0 convites para `initial_email`,
    cria exclusivamente um registro em `convites_usuario` (sem instanciar linha prematura em `usuarios`)
    com `colaborador_id = NULL` e `role = 'admin'`, TTL de 24h.
    """
    if not initial_email or not initial_email.strip():
        if repo.contar_usuarios_ativos() == 0:
            logger.warning(
                "[KAIRÓS DAY-0 WARNING] Base sem usuários ativos e INITIAL_ADMIN_EMAIL não configurado. "
                "Provisionamento aguarda configuração de ambiente."
            )
        return None

    email_norm = initial_email.strip().lower()
    if repo.contar_usuarios_ativos() > 0 or repo.contar_convites_por_email(email_norm) > 0:
        return None

    raw_token, token_hash = gerar_par_token_convite()
    now_utc = datetime.now(timezone.utc)
    ttl_horas = INVITE_TTL_HOURS["admin"]
    expira_utc = now_utc + timedelta(hours=ttl_horas)

    convite_data = {
        "token_hash": token_hash,
        "email": email_norm,
        "role": "admin",
        "colaborador_id": None,
        "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revogado": 0,
        "criado_por_usuario_id": None,
    }
    convite_id = repo.criar_convite(convite_data)
    repo.salvar_configuracao("initial_admin_seeded", "1")

    link = f"{obter_url_base_frontend()}/onboarding?token={raw_token}"
    email_sender.enviar_email_convite(
        destinatario=email_norm,
        nome="Administrador de Setup (Day-0)",
        link_onboarding=link,
        expira_em_horas=ttl_horas
    )
    repo.registrar_auditoria_lgpd(
        usuario_id=None,
        acao="PROVISIONAMENTO_DAY0",
        tipo_recurso="convites_usuario",
        recurso_id=str(convite_id),
        detalhes=json.dumps({"email": email_norm, "role": "admin", "origem": "SYSTEM_BOOTSTRAP"}),
        ip_origem="127.0.0.1"
    )
    return {
        "convite_id": convite_id,
        "email": email_norm,
        "role": "admin",
        "expira_em": convite_data["expira_em"],
        "token": raw_token,
        "link_onboarding": link,
    }


def solicitar_criacao_convite(
    req: CriarConviteRequest,
    admin_user: dict,
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    role = (req.role or "colaborador").strip().lower()
    if role not in VALID_ROLES:
        raise BusinessRuleError(f"Perfil '{role}' inválido. Permitidos: {VALID_ROLES}.")

    colab = None
    if req.colaborador_id is not None:
        colab = repo.buscar_colaborador_por_id(req.colaborador_id)
        if not colab:
            raise ResourceNotFoundError(f"Colaborador ID {req.colaborador_id} não encontrado.")

    email_raw = req.email or (colab.get("email") if colab else None)
    if not email_raw or "@" not in email_raw.strip():
        raise BusinessRuleError("E-mail corporativo válido é obrigatório para emissão do convite.")

    email_norm = email_raw.strip().lower()
    existing_user = repo.buscar_usuario_por_email(email_norm)
    if existing_user:
        raise ConflictError(f"Já existe um usuário ativo cadastrado para o e-mail '{email_norm}'.")

    # Revoga convites pendentes anteriores para o mesmo destinatário
    repo.revogar_convites_por_email(email_norm)

    raw_token, token_hash = gerar_par_token_convite()
    now_utc = datetime.now(timezone.utc)
    ttl_horas = INVITE_TTL_HOURS[role]
    expira_utc = now_utc + timedelta(hours=ttl_horas)

    convite_data = {
        "token_hash": token_hash,
        "email": email_norm,
        "role": role,
        "colaborador_id": req.colaborador_id,
        "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revogado": 0,
        "criado_por_usuario_id": admin_user["id"],
    }
    convite_id = repo.criar_convite(convite_data)

    nome_destinatario = (colab.get("nome") if colab else None) or email_norm.split("@")[0].replace(".", " ").title()
    link = f"{obter_url_base_frontend()}/onboarding?token={raw_token}"
    email_sender.enviar_email_convite(
        destinatario=email_norm,
        nome=nome_destinatario,
        link_onboarding=link,
        expira_em_horas=ttl_horas
    )

    repo.registrar_auditoria_lgpd(
        usuario_id=admin_user["id"],
        acao="EMISSAO_CONVITE",
        tipo_recurso="convites_usuario",
        recurso_id=str(convite_id),
        detalhes=json.dumps({
            "email": email_norm,
            "role": role,
            "colaborador_id": req.colaborador_id,
            "ttl_horas": ttl_horas,
        }),
        ip_origem=client_ip
    )

    return {
        "id": convite_id,
        "email": email_norm,
        "role": role,
        "colaborador_id": req.colaborador_id,
        "colaborador_nome": colab.get("nome") if colab else None,
        "criado_em": convite_data["criado_em"],
        "expira_em": convite_data["expira_em"],
        "expira_em_horas": ttl_horas,
        "status": "PENDENTE",
        "link_onboarding": link,
        "token": raw_token,
    }


def _parse_iso_utc(iso_str: str) -> datetime:
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def validar_token_convite(
    raw_token: Optional[str],
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    identificador = f"invite_val:{client_ip}"
    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise RateLimitExceededError(
            f"Muitas tentativas de validação. Aguarde {restantes} segundos.",
            retry_after=restantes
        )

    if not raw_token or not raw_token.strip():
        RateLimiter.record_failure(identificador)
        raise ConviteInvalidoError("Token de convite ausente ou inválido.")

    token_hash = calcular_hash_token(raw_token)
    convite = repo.buscar_convite_por_hash(token_hash)

    if not convite:
        permit, segs = RateLimiter.record_failure(identificador)
        if not permit:
            raise RateLimitExceededError(
                f"Limite de tentativas excedido. Aguarde {segs} segundos.",
                retry_after=segs
            )
        raise ConviteInvalidoError("Token de convite inválido ou inexistente.")

    if convite.get("usado_em"):
        raise ConviteInvalidoError("Este convite já foi utilizado para ativação de conta.")

    if convite.get("revogado"):
        raise ConviteInvalidoError("Este convite foi revogado porque um novo link foi emitido.")

    now_utc = datetime.now(timezone.utc)
    expira_dt = _parse_iso_utc(convite["expira_em"])
    if now_utc >= expira_dt:
        raise ConviteExpiradoError(
            email=convite["email"],
            mensagem="Este link de convite expirou. Solicite um novo link para o seu e-mail."
        )

    empresa_padrao = repo.obter_empresa_padrao()
    empresa_nome = convite.get("empresa_nome") or empresa_padrao.get("razao_social", "Kairós Corporativo")
    nome = convite.get("colaborador_nome") or (
        "Administrador Corporativo" if convite["role"] == "admin" else convite["email"].split("@")[0].title()
    )

    return {
        "valido": True,
        "convite_id": convite["id"],
        "email": convite["email"],
        "role": convite["role"],
        "colaborador_id": convite.get("colaborador_id"),
        "nome": nome,
        "colaborador_nome": nome,
        "empresa": empresa_nome,
        "empresa_nome": empresa_nome,
        "matricula": convite.get("matricula") or ("ADM-SETUP" if convite["role"] == "admin" else "N/A"),
        "cargo": convite.get("cargo") or convite["role"].upper(),
        "expira_em": convite["expira_em"],
        "status": "PENDENTE",
    }


def concluir_onboarding_convite(
    req: ConcluirOnboardingRequest,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    dados_convite = validar_token_convite(req.token, repo, client_ip=client_ip)
    validar_forca_senha(req.senha, req.confirmacao_senha)

    senha_hash = SecurityEngine.hash_password(req.senha)
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    user_dict = repo.criar_ou_ativar_usuario_onboarding({
        "email": dados_convite["email"],
        "senha_hash": senha_hash,
        "role": dados_convite["role"],
        "colaborador_id": dados_convite.get("colaborador_id"),
        "termo_lgpd_versao": req.termo_lgpd_versao,
        "ip_origem": client_ip,
        "criado_em": now_iso,
    })

    repo.marcar_convite_usado(dados_convite["convite_id"], usado_em=now_utc_str)

    repo.registrar_auditoria_lgpd(
        usuario_id=user_dict["id"],
        acao="ONBOARDING_CONCLUIDO",
        tipo_recurso="usuarios",
        recurso_id=str(user_dict["id"]),
        detalhes=json.dumps({
            "convite_id": dados_convite["convite_id"],
            "email": user_dict["email"],
            "role": user_dict["role"],
            "termo_lgpd_versao": req.termo_lgpd_versao,
        }),
        ip_origem=client_ip
    )

    token_data = {
        "sub": str(user_dict["id"]),
        "email": user_dict["email"],
        "role": user_dict["role"],
        "colaborador_id": user_dict.get("colaborador_id"),
        "tv": int(user_dict.get("token_version") or 1),
    }
    access_token = SecurityEngine.create_access_token(token_data)
    refresh_token = SecurityEngine.create_refresh_token(token_data)

    user_payload = {
        "id": user_dict["id"],
        "email": user_dict["email"],
        "role": user_dict["role"],
        "colaborador_id": user_dict.get("colaborador_id"),
        "colaborador_nome": user_dict.get("colaborador_nome") or dados_convite["nome"],
        "termo_lgpd_aceito": True,
    }

    return {
        "sucesso": True,
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in_minutes": ACCESS_TOKEN_EXPIRE_MINUTES,
        "user": user_payload,
        "usuario": user_payload,
    }


def autosservico_reenvio_convite(
    email: str,
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Auto-serviço público para reenvio de convite expirado:
    - Aplica rate limit por IP;
    - Aplica cooldown de 15 minutos por destinatário;
    - Retorna invariavelmente blind response (200 OK) para impedir enumeração de contas.
    """
    identificador = f"resend_self:{client_ip}"
    permitido, restantes = RateLimiter.check_rate_limit(identificador)
    if not permitido:
        raise RateLimitExceededError(
            f"Limite de solicitações excedido. Aguarde {restantes} segundos.",
            retry_after=restantes
        )
    RateLimiter.record_failure(identificador)

    blind_msg = "Se houver um convite elegível para este endereço, um novo link de ativação foi encaminhado."
    if not email or "@" not in email:
        return {"sucesso": True, "mensagem": blind_msg}

    email_norm = email.strip().lower()
    # Se já possui usuário ativo, não emite convite e retorna blind response
    if repo.buscar_usuario_por_email(email_norm):
        return {"sucesso": True, "mensagem": blind_msg}

    ultimo = repo.buscar_ultimo_convite_por_email(email_norm)
    if not ultimo or ultimo.get("usado_em"):
        return {"sucesso": True, "mensagem": blind_msg}

    now_utc = datetime.now(timezone.utc)
    criado_dt = _parse_iso_utc(ultimo["criado_em"])
    # Cooldown de 15 minutos contra e-mail bombing
    if (now_utc - criado_dt).total_seconds() < RESEND_COOLDOWN_SECONDS:
        exp_dt = _parse_iso_utc(ultimo["expira_em"])
        # Se o convite atual ainda está vigente e foi emitido há menos de 15m, silencia o reenvio
        if now_utc < exp_dt:
            return {"sucesso": True, "mensagem": blind_msg}

    repo.revogar_convites_por_email(email_norm)
    role = ultimo["role"]
    ttl_horas = INVITE_TTL_HOURS.get(role, 168)
    raw_token, token_hash = gerar_par_token_convite()
    expira_utc = now_utc + timedelta(hours=ttl_horas)

    novo_id = repo.criar_convite({
        "token_hash": token_hash,
        "email": email_norm,
        "role": role,
        "colaborador_id": ultimo.get("colaborador_id"),
        "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revogado": 0,
        "criado_por_usuario_id": ultimo.get("criado_por_usuario_id"),
    })

    nome = ultimo.get("colaborador_nome") or email_norm.split("@")[0].title()
    link = f"{obter_url_base_frontend()}/onboarding?token={raw_token}"
    email_sender.enviar_email_convite(
        destinatario=email_norm,
        nome=nome,
        link_onboarding=link,
        expira_em_horas=ttl_horas
    )

    repo.registrar_auditoria_lgpd(
        usuario_id=None,
        acao="AUTOSSERVICO_REENVIO_CONVITE",
        tipo_recurso="convites_usuario",
        recurso_id=str(novo_id),
        detalhes=json.dumps({"email": email_norm, "role": role}),
        ip_origem=client_ip
    )

    return {"sucesso": True, "mensagem": blind_msg}


def reenviar_convite(
    convite_id: int,
    admin_user: dict,
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    convite = repo.buscar_convite_por_id(convite_id)
    if not convite:
        raise ResourceNotFoundError(f"Convite ID {convite_id} não encontrado.")
    if convite.get("usado_em"):
        raise BusinessRuleError("Não é possível reenviar um convite que já foi concluído.")

    email_norm = convite["email"].lower().strip()
    repo.revogar_convites_por_email(email_norm)

    role = convite["role"]
    ttl_horas = INVITE_TTL_HOURS.get(role, 168)
    raw_token, token_hash = gerar_par_token_convite()
    now_utc = datetime.now(timezone.utc)
    expira_utc = now_utc + timedelta(hours=ttl_horas)

    novo_convite_data = {
        "token_hash": token_hash,
        "email": email_norm,
        "role": role,
        "colaborador_id": convite.get("colaborador_id"),
        "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "revogado": 0,
        "criado_por_usuario_id": admin_user["id"],
    }
    novo_id = repo.criar_convite(novo_convite_data)

    nome = convite.get("colaborador_nome") or email_norm.split("@")[0].title()
    link = f"{obter_url_base_frontend()}/onboarding?token={raw_token}"
    email_sender.enviar_email_convite(
        destinatario=email_norm,
        nome=nome,
        link_onboarding=link,
        expira_em_horas=ttl_horas
    )

    repo.registrar_auditoria_lgpd(
        usuario_id=admin_user["id"],
        acao="REENVIO_CONVITE_ADMIN",
        tipo_recurso="convites_usuario",
        recurso_id=str(novo_id),
        detalhes=json.dumps({
            "convite_anterior_id": convite_id,
            "email": email_norm,
            "role": role,
        }),
        ip_origem=client_ip
    )

    return {
        "id": novo_id,
        "email": email_norm,
        "role": role,
        "colaborador_id": convite.get("colaborador_id"),
        "colaborador_nome": convite.get("colaborador_nome"),
        "criado_em": novo_convite_data["criado_em"],
        "expira_em": novo_convite_data["expira_em"],
        "expira_em_horas": ttl_horas,
        "status": "PENDENTE",
        "link_onboarding": link,
        "token": raw_token,
    }


def validar_restricao_multi_admin(
    user_id_alvo: int,
    repo: IdentidadeRepositoryPort,
    nova_role: Optional[str] = None,
    inativando: bool = False
) -> dict:
    """
    Aplica a invariante matemática de Governança Multi-Admin: `(total_admins_ativos - 1) < 2`.
    Executada sob trava exclusiva na camada de infraestrutura via `executar_com_trava_admin`.
    """
    usuario_alvo = repo.buscar_usuario_por_id(user_id_alvo)
    if not usuario_alvo:
        raise ResourceNotFoundError(f"Usuário ID {user_id_alvo} não encontrado.")

    # Se o usuário não é admin ou já está inativo, a operação não reduz o quórum de administradores ativos
    if usuario_alvo["role"] != "admin" or not usuario_alvo.get("ativo", 1):
        return usuario_alvo

    if inativando or (nova_role and nova_role != "admin"):
        total_admins_ativos = repo.contar_admins_ativos()
        if (total_admins_ativos - 1) < 2:
            raise MultiAdminViolationError(
                "Operação bloqueada pela Governança Multi-Admin: O sistema exige no mínimo "
                "2 administradores corporativos ativos. Ative um novo administrador antes de "
                "remover ou alterar a função deste usuário."
            )

    return usuario_alvo


def alterar_role_usuario(
    user_id_alvo: int,
    nova_role: str,
    admin_user: dict,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    role_norm = (nova_role or "").strip().lower()
    if role_norm not in VALID_ROLES:
        raise BusinessRuleError(f"Perfil '{nova_role}' inválido. Permitidos: {VALID_ROLES}.")

    def _executar(repo_tx: IdentidadeRepositoryPort) -> dict:
        usuario_alvo = validar_restricao_multi_admin(
            user_id_alvo=user_id_alvo,
            repo=repo_tx,
            nova_role=role_norm,
            inativando=False
        )
        role_anterior = usuario_alvo["role"]
        repo_tx.atualizar_role_usuario(user_id_alvo, role_norm)
        repo_tx.registrar_auditoria_lgpd(
            usuario_id=admin_user["id"],
            acao="ALTERACAO_ROLE_USUARIO",
            tipo_recurso="usuarios",
            recurso_id=str(user_id_alvo),
            detalhes=json.dumps({
                "email": usuario_alvo["email"],
                "role_anterior": role_anterior,
                "nova_role": role_norm,
            }),
            ip_origem=client_ip
        )
        return {
            "sucesso": True,
            "id": user_id_alvo,
            "email": usuario_alvo["email"],
            "role_anterior": role_anterior,
            "nova_role": role_norm,
        }

    return repo.executar_com_trava_admin(_executar)


def inativar_conta_usuario(
    user_id_alvo: int,
    admin_user: dict,
    repo: IdentidadeRepositoryPort,
    client_ip: str = "127.0.0.1"
) -> dict:
    def _executar(repo_tx: IdentidadeRepositoryPort) -> dict:
        usuario_alvo = validar_restricao_multi_admin(
            user_id_alvo=user_id_alvo,
            repo=repo_tx,
            inativando=True
        )
        repo_tx.inativar_usuario(user_id_alvo)
        repo_tx.registrar_auditoria_lgpd(
            usuario_id=admin_user["id"],
            acao="DESCOMISSIONAMENTO_USUARIO",
            tipo_recurso="usuarios",
            recurso_id=str(user_id_alvo),
            detalhes=json.dumps({
                "email": usuario_alvo["email"],
                "role": usuario_alvo["role"],
                "ativo": 0,
            }),
            ip_origem=client_ip
        )
        return {
            "sucesso": True,
            "id": user_id_alvo,
            "email": usuario_alvo["email"],
            "ativo": False,
            "mensagem": "Conta de usuário inativada com segurança.",
        }

    return repo.executar_com_trava_admin(_executar)


def criar_lote_convites(
    colaborador_ids: List[int],
    admin_user_id: int,
    repo: IdentidadeRepositoryPort
) -> Tuple[dict, List[dict]]:
    if not colaborador_ids:
        raise BusinessRuleError("A lista de colaboradores para emissão em lote não pode estar vazia.")

    tarefas: List[dict] = []
    seen_ids = set()
    for cid in colaborador_ids:
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        colab = repo.buscar_colaborador_por_id(cid)
        if not colab:
            continue
        email = (colab.get("email") or "").strip().lower()
        if not email or "@" not in email:
            continue
        # Se já possui usuário ativo, pula
        if repo.buscar_usuario_por_email(email):
            continue
        tarefas.append({
            "colaborador_id": cid,
            "email": email,
            "nome": colab["nome"],
            "role": "colaborador",
        })

    batch_id = str(uuid.uuid4())
    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lote_meta = {
        "id": batch_id,
        "batch_id": batch_id,
        "total": len(tarefas),
        "enviados": 0,
        "falhas": 0,
        "status": "processando" if tarefas else "concluido",
        "criado_em": now_utc_str,
        "criado_por": admin_user_id,
    }
    repo.salvar_lote_convite(lote_meta)
    return lote_meta, tarefas


def processar_envio_lote_convites(
    lote_id: str,
    tarefas_envio: List[dict],
    repo: IdentidadeRepositoryPort,
    email_sender: EmailSenderPort,
    admin_user_id: Optional[int] = None,
    client_ip: str = "127.0.0.1"
) -> dict:
    """
    Executa o despacho de convites em lote gerenciando conexões de ciclo curto
    e comitando progresso periodicamente a cada 25 envios.
    """
    enviados = 0
    falhas = 0
    total = len(tarefas_envio)

    if total == 0:
        repo.atualizar_progresso_lote_convite(lote_id, 0, 0, "concluido")
        return {"batch_id": lote_id, "total": 0, "enviados": 0, "falhas": 0, "status": "concluido"}

    for idx, item in enumerate(tarefas_envio, start=1):
        try:
            email_norm = item["email"].lower().strip()
            role = item.get("role", "colaborador")
            ttl_horas = INVITE_TTL_HOURS.get(role, 168)
            repo.revogar_convites_por_email(email_norm)

            raw_token, token_hash = gerar_par_token_convite()
            now_utc = datetime.now(timezone.utc)
            expira_utc = now_utc + timedelta(hours=ttl_horas)

            repo.criar_convite({
                "token_hash": token_hash,
                "email": email_norm,
                "role": role,
                "colaborador_id": item.get("colaborador_id"),
                "criado_em": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "expira_em": expira_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "revogado": 0,
                "criado_por_usuario_id": admin_user_id,
            })

            link = f"{obter_url_base_frontend()}/onboarding?token={raw_token}"
            ok = email_sender.enviar_email_convite(
                destinatario=email_norm,
                nome=item.get("nome") or email_norm,
                link_onboarding=link,
                expira_em_horas=ttl_horas
            )
            if ok:
                enviados += 1
            else:
                falhas += 1
        except Exception as exc:
            logger.error(f"Erro ao processar item do lote {lote_id}: {exc}")
            falhas += 1

        if idx % 25 == 0 or idx == total:
            status_atual = "concluido" if idx == total else "processando"
            repo.atualizar_progresso_lote_convite(lote_id, enviados, falhas, status_atual)

    repo.registrar_auditoria_lgpd(
        usuario_id=admin_user_id,
        acao="DISPARO_CONVITE_LOTE",
        tipo_recurso="lotes_convite",
        recurso_id=lote_id,
        detalhes=json.dumps({"total": total, "enviados": enviados, "falhas": falhas}),
        ip_origem=client_ip
    )

    return {
        "batch_id": lote_id,
        "total": total,
        "enviados": enviados,
        "falhas": falhas,
        "status": "concluido",
    }


def consultar_status_lote_convites(lote_id: str, repo: IdentidadeRepositoryPort) -> dict:
    lote = repo.buscar_lote_convite(lote_id)
    if not lote:
        raise ResourceNotFoundError(f"Lote de convites '{lote_id}' não encontrado.")
    return {
        "batch_id": lote["id"],
        "total": lote["total"],
        "enviados": lote["enviados"],
        "falhas": lote["falhas"],
        "status": lote["status"],
        "criado_em": lote["criado_em"],
    }


def obter_estado_governanca_iam(repo: IdentidadeRepositoryPort) -> dict:
    usuarios = repo.listar_usuarios()
    admins_ativos = [u for u in usuarios if u["role"] == "admin" and u.get("ativo", 1)]
    admins_rh_ativos = [u for u in admins_ativos if u.get("colaborador_id") is not None]
    setup_accounts = [u for u in usuarios if u["role"] == "admin" and u.get("colaborador_id") is None]

    total_usuarios_ativos = sum(1 for u in usuarios if u.get("ativo", 1))
    total_admins_ativos = len(admins_ativos)

    if total_usuarios_ativos == 0:
        seeded = repo.obter_configuracao("initial_admin_seeded")
        estado = "BOOTSTRAP" if seeded == "1" else "ZERO_STATE"
    elif total_admins_ativos < 2:
        estado = "DEV_ACTIVE"
    else:
        any_setup_inativo = any(not u.get("ativo", 1) for u in setup_accounts)
        if any_setup_inativo and len(admins_rh_ativos) >= 2:
            estado = "DECOMMISSIONED"
        else:
            estado = "FULLY_GOVERNED"

    return {
        "estado_governanca": estado,
        "total_admins_ativos": total_admins_ativos,
        "total_usuarios_ativos": total_usuarios_ativos,
        "quorum_minimo_atingido": total_admins_ativos >= 2,
        "usuarios": usuarios,
    }
