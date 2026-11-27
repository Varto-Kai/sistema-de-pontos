import concurrent.futures
import os
import pytest
from sqlalchemy import bindparam, text

from backend.database import get_connection, maybe_auto_migrate
from backend.domains.rep_p import RegistroPontoRequest, registrar_ponto_online
from backend.repositories.sql_repositories import SqlRepPRepository
from backend.security import SecurityEngine
from tests.conftest import _build_test_database_url


@pytest.mark.integration
def test_postgres_sqlalchemy_core_contracts_and_qmark_in_literals():
    """
    Valida contratos da ADR-008 no PostgreSQL real:
    1. Parâmetros nomeados preservam '?' dentro de literais de texto (sem regex frágil).
    2. bindparam(..., expanding=True) funciona com listas dinâmicas IN (...).
    3. maybe_auto_migrate() é fail-safe (False por padrão e bloqueado em production).
    4. Trava _test rejeita nomes de banco de teste sem sufixo _test.
    """
    # 1. '?' dentro de string literal + RETURNING id
    justificativa_com_interrogacao = "Posso sair mais cedo hoje? Consulta às 16:00?"
    with get_connection() as conn:
        ajuste_id = int(
            conn.execute(
                text("""
                    INSERT INTO ajustes (
                        colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste,
                        justificativa, motivo_legal, status
                    ) VALUES (
                        :cid, '2026-11-27', '16:00', 'INCLUSAO_PONTO',
                        :justificativa, 'Teste literal ?', 'PENDENTE'
                    )
                    RETURNING id
                """),
                {"cid": 1, "justificativa": justificativa_com_interrogacao},
            ).scalar_one()
        )
        row = conn.execute(
            text("SELECT justificativa FROM ajustes WHERE id = :ajuste_id"),
            {"ajuste_id": ajuste_id},
        ).mappings().first()
        assert row is not None
        assert row["justificativa"] == justificativa_com_interrogacao

        # 2. bindparam(..., expanding=True)
        stmt = text("SELECT id FROM colaboradores WHERE id IN :ids ORDER BY id ASC").bindparams(
            bindparam("ids", expanding=True)
        )
        ids = [r["id"] for r in conn.execute(stmt, {"ids": [1, 2]}).mappings().all()]
        assert ids == [1, 2]

        conn.execute(text("DELETE FROM ajustes WHERE id = :ajuste_id"), {"ajuste_id": ajuste_id})
        conn.commit()


def test_auto_migrate_failsafe_and_test_db_guard(monkeypatch):
    """Valida padrão fail-safe de AUTO_MIGRATE e trava obrigatória _test."""
    monkeypatch.delenv("AUTO_MIGRATE", raising=False)
    monkeypatch.setenv("ENVIRONMENT", "development")
    assert maybe_auto_migrate() is False

    monkeypatch.setenv("AUTO_MIGRATE", "true")
    monkeypatch.setenv("ENVIRONMENT", "production")
    assert maybe_auto_migrate() is False

    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/kairos_ponto")
    with pytest.raises(RuntimeError, match="_test"):
        _build_test_database_url()


@pytest.mark.integration
def test_postgres_concurrent_punches_atomic_nsr():
    """
    Valida a serialização atômica de NSR sob alta concorrência contra o PostgreSQL de testes:
    20 batidas simultâneas com 4 threads trabalhadoras sem colisões, sem lacunas e sem timeouts.
    """
    with get_connection() as conn:
        conn.execute(text("TRUNCATE TABLE marcacoes, event_store, projection_watermarks RESTART IDENTITY CASCADE;"))
        conn.commit()

    def registrar_batida(idx: int):
        repo = SqlRepPRepository()
        req = RegistroPontoRequest(
            tipo_coletor="01",
            latitude=-23.561414,
            longitude=-46.655881,
            senha="colab123",
            idempotency_key=f"concurrent-test-key-{idx}",
        )
        user = {
            "colaborador_id": 1,
            "cpf": "12345678901",
            "role": "colaborador",
            "senha_hash": SecurityEngine.hash_password("colab123"),
        }
        return registrar_ponto_online(req=req, user=user, repo=repo)

    total_batidas = 20
    resultados = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(registrar_batida, i) for i in range(total_batidas)]
        for f in concurrent.futures.as_completed(futures):
            res = f.result()
            assert res["sucesso"] is True
            resultados.append(res["comprovante"])

    assert len(resultados) == total_batidas
    nsrs = sorted([r["nsr"] for r in resultados])
    assert len(set(nsrs)) == total_batidas, f"NSRs duplicados detectados sob concorrência: {nsrs}"
    assert nsrs == list(range(1, total_batidas + 1)), f"NSRs esperados de 1 a {total_batidas}, obtidos: {nsrs}"
