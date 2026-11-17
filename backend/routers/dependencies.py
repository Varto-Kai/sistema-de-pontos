import os
"""
Camada Interface Adapters — Provedores de Injeção de Dependência FastAPI (`Depends`).

Conecta os Controllers HTTP (`backend/routers/`) aos Casos de Uso (`backend/domains/`)
injetando as implementações concretas dos Repositórios SQL (`backend/repositories/`).
"""
from typing import Optional, List
from fastapi import Depends, Header, Request

from ..core.ports import (
    IdentidadeRepositoryPort,
    RepPRepositoryPort,
    CltRepositoryPort,
    PtrpRepositoryPort,
    FiscalRepositoryPort,
    ColaboradoresRepositoryPort,
    AtestadosRepositoryPort,
    PendenciasRepositoryPort,
    AssinaturasRepositoryPort,
    FeriasRepositoryPort,
    DocumentosRepositoryPort,
    AdmissoesRepositoryPort,
    EmailSenderPort,
    EscalasProjectionPort,
    BiometriaFacialPort,
)
from ..core.events import EventStorePort
from ..repositories import (
    SqlIdentidadeRepository,
    SqlRepPRepository,
    SqlCltRepository,
    SqlPtrpRepository,
    SqlFiscalRepository,
    SqlColaboradoresRepository,
    SqlAtestadosRepository,
    SqlPendenciasRepository,
    SqlAssinaturasRepository,
    SqlFeriasRepository,
    SqlDocumentosRepository,
    SqlAdmissoesRepository,
    SqlEscalasProjectionRepository,
    SqlEventStoreRepository,
    SqlUnitOfWork,
)
from ..adapters import ConsoleEmailSenderAdapter, SMTPEmailSenderAdapter
from ..domains.identidade import validar_sessao_token, verificar_permissao_rbac

_default_console_sender = ConsoleEmailSenderAdapter()


def get_identidade_repo() -> IdentidadeRepositoryPort:
    return SqlIdentidadeRepository()


def get_colaboradores_repo() -> ColaboradoresRepositoryPort:
    return SqlColaboradoresRepository()


def get_atestados_repo() -> AtestadosRepositoryPort:
    return SqlAtestadosRepository()


def get_pendencias_repo() -> PendenciasRepositoryPort:
    return SqlPendenciasRepository()


def get_assinaturas_repo() -> AssinaturasRepositoryPort:
    return SqlAssinaturasRepository()


def get_ferias_repo() -> FeriasRepositoryPort:
    return SqlFeriasRepository()


def get_documentos_repo() -> DocumentosRepositoryPort:
    return SqlDocumentosRepository()


def get_admissoes_repo() -> AdmissoesRepositoryPort:
    return SqlAdmissoesRepository()


def get_email_sender() -> EmailSenderPort:
    env = os.getenv("ENVIRONMENT", "development").lower()
    if env == "production" and os.getenv("SMTP_HOST"):
        return SMTPEmailSenderAdapter()
    return _default_console_sender


def get_rep_p_repo() -> RepPRepositoryPort:
    return SqlRepPRepository()


def get_clt_repo() -> CltRepositoryPort:
    return SqlCltRepository()


def get_ptrp_repo() -> PtrpRepositoryPort:
    return SqlPtrpRepository()


def get_fiscal_repo() -> FiscalRepositoryPort:
    return SqlFiscalRepository()


def get_escalas_projection_repo() -> EscalasProjectionPort:
    return SqlEscalasProjectionRepository()


def get_event_store_repo() -> EventStorePort:
    return SqlEventStoreRepository()


def get_uow() -> SqlUnitOfWork:
    return SqlUnitOfWork()


TRUSTED_PROXIES = set(filter(None, [
    p.strip() for p in os.getenv("TRUSTED_PROXIES", "").split(",")
]))

def extract_client_ip(request: Request) -> str:
    peer_ip = request.client.host if request.client else "127.0.0.1"
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for and peer_ip in TRUSTED_PROXIES:
        return x_forwarded_for.split(",")[0].strip()
    return peer_ip


def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(None),
    repo: IdentidadeRepositoryPort = Depends(get_identidade_repo)
) -> dict:
    """
    Adapter HTTP FastAPI que extrai o token JWT de `Authorization: Bearer` ou cookie
    e delega a validação de sessão ao Caso de Uso `validar_sessao_token`.
    """
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")

    return validar_sessao_token(token=token, repo=repo)


def require_role(allowed_roles: List[str]):
    def role_checker(user: dict = Depends(get_current_user)):
        return verificar_permissao_rbac(user=user, allowed_roles=allowed_roles)
    return role_checker


from ..adapters.biometria import LocalBiometriaAdapter
_biometria_adapter = LocalBiometriaAdapter()

def get_biometria_port() -> BiometriaFacialPort:
    return _biometria_adapter


from ..core.ports import TotensRepositoryPort
from ..repositories.sql_totens import SqlTotensRepository
from ..domains.totens import autenticar_estacao_totem

def get_totens_repo() -> TotensRepositoryPort:
    return SqlTotensRepository()

def get_current_totem(
    x_totem_token: Optional[str] = Header(None, alias="X-Totem-Token"),
    repo: TotensRepositoryPort = Depends(get_totens_repo),
) -> dict:
    return autenticar_estacao_totem(token=x_totem_token, repo=repo)


from ..core.ports import OrganogramaRepositoryPort, RelatoriosRepositoryPort
from ..repositories.sql_organograma import SqlOrganogramaRepository
from ..repositories.sql_relatorios import SqlRelatoriosRepository

def get_organograma_repo() -> OrganogramaRepositoryPort:
    return SqlOrganogramaRepository()

def get_relatorios_repo() -> RelatoriosRepositoryPort:
    return SqlRelatoriosRepository()


