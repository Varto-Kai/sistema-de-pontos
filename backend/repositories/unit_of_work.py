"""
Implementação Concreta de Unit of Work (TASK-092 / TASK-132 / ADR-003, ADR-006 & ADR-008).

Garante que múltiplas operações de leitura e escrita compartilhem a mesma conexão
com banco e comitem ou revertam em bloco atomicamente (ACID), além de encapsular
travas consultivas transacionais nativas do PostgreSQL (`lock_mode="nsr"` ou `"admin"`).
"""
import logging
from typing import Any, Optional

from sqlalchemy import text

from ..core.ports import UnitOfWorkPort
from ..database import get_connection

logger = logging.getLogger(__name__)

_PG_ADVISORY_LOCKS = {
    "nsr": 1001,
    "admin": 2001,
}


class SqlUnitOfWork(UnitOfWorkPort):
    def __init__(self, conn: Optional[Any] = None, lock_mode: Optional[str] = None):
        if lock_mode not in (None, "nsr", "admin"):
            raise ValueError(f"lock_mode inválido: {lock_mode!r}")
        self._external_conn = conn is not None
        self.conn = conn
        self.lock_mode = lock_mode
        self._in_tx = False
        self._repo_cache: dict[type, Any] = {}

    def __enter__(self) -> "SqlUnitOfWork":
        if self.conn is None:
            self.conn = get_connection()

        if self.lock_mode is not None:
            lock_id = _PG_ADVISORY_LOCKS[self.lock_mode]
            self.conn.execute(text(f"SELECT pg_advisory_xact_lock({lock_id});"))

        self._in_tx = True
        return self

    def commit(self) -> None:
        if self.conn and self._in_tx:
            self.conn.commit()
            self._in_tx = False

    def rollback(self) -> None:
        if self.conn and self._in_tx:
            try:
                self.conn.rollback()
            except Exception:
                logger.exception("Falha ao executar rollback no SqlUnitOfWork (lock_mode=%s)", self.lock_mode)
            finally:
                self._in_tx = False

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is not None:
                self.rollback()
            elif self._in_tx:
                self.commit()
        finally:
            if not self._external_conn and self.conn is not None:
                try:
                    self.conn.close()
                except Exception:
                    logger.exception("Falha ao fechar conexão no SqlUnitOfWork")
                finally:
                    self.conn = None

    def repo(self, repo_cls):
        """Retorna uma instância de repo_cls amarrada à conexão transacional ativa deste UoW."""
        if repo_cls not in self._repo_cache:
            self._repo_cache[repo_cls] = repo_cls(conn=self.conn)
        return self._repo_cache[repo_cls]
