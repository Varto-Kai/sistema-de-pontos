"""
Classe base para repositórios SQL (`SqlRepositoryBase`).

Centraliza o ciclo de vida da conexão (`get_connection`) para que todos os
repositórios compartilhem uma única semântica de sessão/transação:
- Quando o repositório recebe `conn` (ex.: via `SqlUnitOfWork`), ele apenas
  reutiliza a conexão emprestada sem confirmar (`commit`), desfazer (`rollback`)
  ou fechá-la antes da hora.
- Quando o repositório atua de forma avulsa (`conn=None`), `_session(write=...)`
  abre a conexão, confirma se `write=True`, desfaz e registra erro se houver
  exceção, e fecha a conexão ao final.
"""
import logging
from contextlib import contextmanager
from typing import Any, Iterator, Optional, Tuple

from ..database import get_connection

logger = logging.getLogger(__name__)


class SqlRepositoryBase:
    """Base comum para adaptadores de persistência SQL."""

    def __init__(self, conn: Optional[Any] = None):
        self._conn = conn

    def _acquire_conn(self) -> Tuple[Any, bool]:
        """Retorna `(conn, own_conn)`. Só fecha/commita quando `own_conn` é True."""
        if self._conn is not None:
            return self._conn, False
        return get_connection(), True

    @contextmanager
    def _session(self, write: bool = False) -> Iterator[Tuple[Any, bool]]:
        """
        Context manager seguro para leitura ou escrita.
        Se a conexão for emprestada (UoW), delega commit/rollback/close ao dono.
        """
        conn, own_conn = self._acquire_conn()
        try:
            yield conn, own_conn
            if own_conn and write:
                conn.commit()
        except Exception:
            if own_conn:
                try:
                    conn.rollback()
                except Exception:
                    logger.exception("Falha ao desfazer transação em conexão avulsa de %s", type(self).__name__)
            raise
        finally:
            if own_conn:
                try:
                    conn.close()
                except Exception:
                    logger.exception("Falha ao fechar conexão avulsa de %s", type(self).__name__)
