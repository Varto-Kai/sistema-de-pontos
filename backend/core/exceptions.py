from typing import Optional, Dict, Any, Union


class DomainError(Exception):
    """
    Exceção base da camada de Domínio e Casos de Uso (Clean Architecture).
    Independente de qualquer framework HTTP ou banco de dados.
    """
    status_code: int = 400

    def __init__(
        self,
        detail: Union[str, Dict[str, Any]],
        status_code: Optional[int] = None,
        headers: Optional[Dict[str, str]] = None
    ):
        super().__init__(str(detail))
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
        self.headers = headers


class BusinessRuleError(DomainError):
    """Violação de regra de negócio (HTTP 400)."""
    status_code = 400


class UnauthorizedError(DomainError):
    """Falha de autenticação ou sessão inválida/expirada (HTTP 401)."""
    status_code = 401


class ForbiddenError(DomainError):
    """Violação de governança RBAC, acesso cruzado ou auto-aprovação EC-002 (HTTP 403)."""
    status_code = 403


class ResourceNotFoundError(DomainError):
    """Entidade ou recurso não encontrado (HTTP 404)."""
    status_code = 404


class ConflictError(DomainError):
    """Conflito de estado ou recurso já existente (HTTP 409)."""
    status_code = 409


class UnprocessableDomainError(DomainError):
    """Entidade ou operação sem pré-condição semântica atendida, ex: rubrica ausente (HTTP 422)."""
    status_code = 422


class RateLimitExceededError(DomainError):
    """Excesso de tentativas de autenticação ou reenvio (HTTP 429)."""
    status_code = 429

    def __init__(
        self,
        detail: Union[str, Dict[str, Any]],
        retry_after: Optional[int] = None,
        status_code: Optional[int] = 429,
        headers: Optional[Dict[str, str]] = None
    ):
        hdrs = dict(headers) if headers else {}
        if retry_after is not None:
            hdrs["Retry-After"] = str(retry_after)
        super().__init__(detail=detail, status_code=status_code, headers=hdrs or None)


class ConviteInvalidoError(DomainError):
    """Token de convite inválido, inexistente, já utilizado ou revogado (HTTP 400)."""
    status_code = 400


class ConviteExpiradoError(DomainError):
    """Token de convite expirado (HTTP 410 Gone)."""
    status_code = 410

    def __init__(self, email: str, mensagem: str = "Convite expirado."):
        detail = {"mensagem": mensagem, "email": email, "status": "expirado"}
        super().__init__(detail=detail, status_code=410)


class MultiAdminViolationError(DomainError):
    """Violação da trava matemática de Governança Multi-Admin (HTTP 403 Forbidden)."""
    status_code = 403


class MigracaoFormatoInvalidoError(DomainError):
    """Formato de planilha inválido ou colunas obrigatórias ausentes na migração (HTTP 422)."""
    status_code = 422


