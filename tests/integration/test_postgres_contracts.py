import os
import concurrent.futures
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool

from backend.database import SQLAlchemyCompatCursor, SQLAlchemyCompatConnection
from backend.security import SecurityEngine
from backend.repositories.sql_repositories import SqlRepPRepository
from backend.domains.rep_p import registrar_ponto_online, RegistroPontoRequest, Portaria671AFD


@pytest.mark.integration
def test_postgres_translate_sql_contracts():
    """Valida as regras de tradução de SQL em tempo de execução para PostgreSQL 16."""
    class DummyRawConn:
        def cursor(self):
            return self
    
    cur = SQLAlchemyCompatCursor(DummyRawConn(), is_postgres=True)

    # 1. BEGIN IMMEDIATE -> Lock consultivo transacional nativo
    sql, ret = cur._translate_sql("BEGIN IMMEDIATE")
    assert sql == "SELECT pg_advisory_xact_lock(1001);"
    assert ret is False

    # 2. Placeholders ? -> %s e RETURNING id
    sql, ret = cur._translate_sql("INSERT INTO marcacoes (colaborador_id, cpf) VALUES (?, ?)")
    assert "%s, %s" in sql
    assert sql.endswith("RETURNING id")
    assert ret is True

    # 3. INSERT OR IGNORE -> ON CONFLICT DO NOTHING
    sql, ret = cur._translate_sql("INSERT OR IGNORE INTO empresas (cnpj) VALUES (?)")
    assert "INSERT INTO empresas (cnpj) VALUES (%s) ON CONFLICT DO NOTHING" in sql
    assert ret is False

    # 4. LIMIT 1 sem ORDER BY -> ORDER BY id ASC LIMIT 1
    sql, ret = cur._translate_sql("SELECT * FROM colaboradores LIMIT 1")
    assert "ORDER BY id ASC LIMIT 1" in sql
    assert ret is False


@pytest.mark.integration
def test_postgres_concurrent_punches_atomic_nsr():
    """
    Valida a serialização atômica de NSR sob alta concorrência contra o PostgreSQL:
    20 batidas simultâneas com 4 threads trabalhadoras sem colisões, sem lacunas e sem timeouts.
    """
    pg_url = os.getenv("DATABASE_URL")
    if not pg_url or not pg_url.startswith("postgresql"):
        pg_user = os.getenv("POSTGRES_USER", "postgres")
        pg_pass = os.getenv("POSTGRES_PASSWORD", "postgres")
        pg_host = os.getenv("POSTGRES_HOST", "localhost")
        pg_port = os.getenv("POSTGRES_PORT", "5432")
        pg_db = os.getenv("POSTGRES_DB", "kairos_ponto")
        pg_url = f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}"

    # Verificar se o PostgreSQL está acessível antes de executar o teste
    try:
        pg_eng = create_engine(
            pg_url,
            poolclass=QueuePool,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 2, "options": "-c lock_timeout=3000 -c statement_timeout=5000"}
        )
        with pg_eng.connect() as conn:
            conn.execute(text("SELECT 1;"))
            # Limpar tabela de marcações para validar NSR começando de 1 a 20 de forma isolada
            conn.execute(text("TRUNCATE TABLE marcacoes RESTART IDENTITY CASCADE;"))
            conn.commit()
    except Exception as e:
        pytest.skip(f"PostgreSQL não acessível em {pg_url} ({e}). Execute 'docker compose up -d'.")

    # Disparar 20 batidas concorrentes
    def registrar_batida(idx: int):
        raw_c = pg_eng.raw_connection()
        compat_conn = SQLAlchemyCompatConnection(raw_c, is_postgres=True)
        repo = SqlRepPRepository(conn=compat_conn)
        req = RegistroPontoRequest(
            tipo_coletor="01",
            latitude=-23.561414,
            longitude=-46.655881,
            senha="colab123",
            idempotency_key=f"concurrent-test-key-{idx}"
        )
        user = {
            "colaborador_id": 1,
            "cpf": "12345678901",
            "role": "colaborador",
            "senha_hash": SecurityEngine.hash_password("colab123")
        }
        return registrar_ponto_online(req=req, user=user, repo=repo)

    total_batidas = 20
    resultados = []
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(registrar_batida, i) for i in range(total_batidas)]
            for f in concurrent.futures.as_completed(futures):
                res = f.result()
                assert res["sucesso"] is True
                resultados.append(res["comprovante"])

        assert len(resultados) == total_batidas

        # Ordenar por NSR e verificar sequência contínua sem lacunas
        nsrs = sorted([r["nsr"] for r in resultados])
        assert len(set(nsrs)) == total_batidas, f"NSRs duplicados detectados sob concorrência: {nsrs}"
        assert nsrs == list(range(1, total_batidas + 1)), f"NSRs esperados de 1 a {total_batidas}, obtidos: {nsrs}"
    finally:
        pg_eng.dispose()
