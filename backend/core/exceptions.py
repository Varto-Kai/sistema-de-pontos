from typing import Optional, Dict


class DomainError(Exception):
    """
    Exceção base da camada de Domínio e Casos de Uso (Clean Architecture).
    Independente de qualquer framework HTTP ou banco de dados.
    """
    status_code: int = 400

    def __init__(
        self,
        detail: str,
        status_code: Optional[int] = None,
        headers: Optional[Dict[str, str]] = None
    ):
        super().__init__(detail)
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


class UnprocessableDomainError(DomainError):
    """Entidade ou operação sem pré-condição semântica atendida, ex: rubrica ausente (HTTP 422)."""
    status_code = 422


class RateLimitExceededError(DomainError):
    """Excesso de tentativas de autenticação (HTTP 429)."""
    status_code = 429

