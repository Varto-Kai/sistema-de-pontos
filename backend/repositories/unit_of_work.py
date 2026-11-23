"""
Implementação Concreta de Unit of Work (TASK-092 / TASK-132 / ADR-003 & ADR-006).

Garante que múltiplas operações de leitura e escrita compartilhem a mesma conexão
com banco e comitem ou revertam em bloco atomicamente (ACID), além de encapsular
travas exclusivas por domínio (`lock_mode="nsr"` ou `"admin"`) na camada de infraestrutura.
"""
import logging
import threading
from typing import Any, Optional

from ..core.ports import UnitOfWorkPort
from ..database import get_connection

logger = logging.getLogger(__name__)

_sqlite_nsr_lock = threading.RLock()
_sqlite_admin_lock = threading.RLock()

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
        self._acquired_lock: Optional[threading.RLock] = None
        self._repo_cache: dict[type, Any] = {}

    def __enter__(self) -> "SqlUnitOfWork":
        if self.conn is None:
            self.conn = get_connection()

        is_pg = getattr(self.conn, "_is_postgres", False)

        if self.lock_mode == "nsr":
            if not is_pg:
                _sqlite_nsr_lock.acquire()
                self._acquired_lock = _sqlite_nsr_lock
                self.conn.cursor().execute("BEGIN IMMEDIATE")
            else:
                self.conn.cursor().execute(f"SELECT pg_advisory_xact_lock({_PG_ADVISORY_LOCKS['nsr']});")
        elif self.lock_mode == "admin":
            if not is_pg:
                _sqlite_admin_lock.acquire()
                self._acquired_lock = _sqlite_admin_lock
                self.conn.cursor().execute("BEGIN IMMEDIATE")
            else:
                self.conn.cursor().execute(f"SELECT pg_advisory_xact_lock({_PG_ADVISORY_LOCKS['admin']});")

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
            if self._acquired_lock is not None:
                lock = self._acquired_lock
                self._acquired_lock = None
                lock.release()

    def repo(self, repo_cls):
        """Retorna uma instância de repo_cls amarrada à conexão transacional ativa deste UoW."""
        if repo_cls not in self._repo_cache:
            self._repo_cache[repo_cls] = repo_cls(conn=self.conn)
        return self._repo_cache[repo_cls]
