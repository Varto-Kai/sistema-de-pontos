import logging
from datetime import datetime, timezone

import pytest

from backend.core.events import AggregateSnapshot, DomainEvent
from backend.database import init_db
from backend.repositories.base import SqlRepositoryBase
from backend.repositories.sql_event_store import SqlEventStoreRepository
from backend.repositories.unit_of_work import SqlUnitOfWork


class _DummyRepo(SqlRepositoryBase):
    def count_empresas(self) -> int:
        with self._session(write=False) as (conn, _):
            row = conn.cursor().execute("SELECT COUNT(*) AS total FROM empresas").fetchone()
            return int(row["total"])

    def insert_empresa(self, nome: str, cnpj: str) -> None:
        with self._session(write=True) as (conn, _):
            conn.cursor().execute(
                "INSERT INTO empresas (razao_social, cnpj) VALUES (?, ?)",
                (nome, cnpj),
            )


@pytest.fixture(autouse=True)
def _setup_db():
    init_db()


def test_repository_base_does_not_commit_or_close_borrowed_uow_connection():
    with SqlUnitOfWork() as uow:
        repo = uow.repo(_DummyRepo)
        antes = repo.count_empresas()
        repo.insert_empresa("Empresa Temp Rollback", "99.999.999/0001-99")
        uow.rollback()

    standalone = _DummyRepo()
    assert standalone.count_empresas() == antes


def test_event_store_does_not_commit_prematurely_inside_uow():
    stream_id = "rep_p-test-uow-rollback"
    event = DomainEvent(
        stream_id=stream_id,
        aggregate_type="rep_p",
        aggregate_id="test-uow-rollback",
        version=1,
        event_type="TesteEvento",
        payload={"valor": 1},
        metadata={},
        ocorrido_em=datetime.now(timezone.utc),
    )

    with pytest.raises(RuntimeError, match="abortar"):
        with SqlUnitOfWork() as uow:
            store = uow.repo(SqlEventStoreRepository)
            store.append_to_stream(stream_id, [event], expected_version=0)
            store.save_snapshot(
                AggregateSnapshot(
                    stream_id=stream_id,
                    version=1,
                    aggregate_type="rep_p",
                    state_payload={"ok": True},
                )
            )
            raise RuntimeError("abortar")

    standalone_store = SqlEventStoreRepository()
    assert standalone_store.read_stream(stream_id) == []
    assert standalone_store.get_latest_snapshot(stream_id) is None


def test_uow_logs_rollback_errors_and_releases_separate_locks(caplog):
    class _BrokenConn:
        _is_postgres = False

        def cursor(self):
            class _C:
                def execute(self, *_args, **_kwargs):
                    return self

            return _C()

        def commit(self):
            pass

        def rollback(self):
            raise OSError("falha simulada no rollback")

        def close(self):
            pass

    with caplog.at_level(logging.ERROR):
        uow = SqlUnitOfWork(conn=_BrokenConn(), lock_mode="nsr")
        with uow:
            uow.rollback()

    assert "Falha ao executar rollback" in caplog.text

    # Verifica que lock_mode="admin" pode ser adquirido normalmente após liberação de "nsr"
    with SqlUnitOfWork(lock_mode="admin") as admin_uow:
        assert admin_uow._in_tx is True
