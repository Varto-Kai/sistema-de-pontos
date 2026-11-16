"""
Implementação Concreta de Unit of Work (TASK-092 / ADR-003 & ADR-006).

Garante que múltiplas operações de leitura e escrita (Event Store e Projeções Relacionais)
compartilhem a mesma conexão com banco e comitem ou revertam em bloco atomicamente (ACID).
"""
from typing import Optional, Any
from ..database import get_connection
from ..core.ports import UnitOfWorkPort


class SqlUnitOfWork(UnitOfWorkPort):
    def __init__(self, conn: Optional[Any] = None):
        self._external_conn = conn is not None
        self.conn = conn
        self._in_tx = False
        self._repo_cache = {}

    def __enter__(self) -> "SqlUnitOfWork":
        if self.conn is None:
            self.conn = get_connection()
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
                pass
            self._in_tx = False

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if exc_type is not None:
            self.rollback()
        elif self._in_tx:
            self.commit()
        if not self._external_conn and self.conn:
            self.conn.close()
            self.conn = None

    def repo(self, repo_cls):
        """Retorna uma instância de repo_cls amarrada à conexão transacional ativa deste UoW."""
        if repo_cls not in self._repo_cache:
            self._repo_cache[repo_cls] = repo_cls(conn=self.conn)
        return self._repo_cache[repo_cls]
