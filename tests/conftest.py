import os
import re

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import make_url

load_dotenv()


def _build_test_database_url() -> str:
    explicit_test_url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if explicit_test_url:
        raw_url = explicit_test_url
    else:
        env_db_url = os.environ.get("DATABASE_URL", "").strip()
        if env_db_url and (make_url(env_db_url).database or "").endswith("_test"):
            raw_url = env_db_url
        elif env_db_url:
            parsed = make_url(env_db_url)
            base_db = parsed.database or "kairos_ponto"
            raw_url = parsed.set(database=f"{base_db}_test").render_as_string(hide_password=False)
        else:
            pg_user = os.getenv("POSTGRES_USER", "postgres")
            pg_pass = os.getenv("POSTGRES_PASSWORD", "postgres")
            pg_host = os.getenv("POSTGRES_HOST", "localhost")
            pg_port = os.getenv("POSTGRES_PORT", "5432")
            pg_db = os.getenv("POSTGRES_DB", "kairos_ponto")
            test_db = pg_db if pg_db.endswith("_test") else f"{pg_db}_test"
            raw_url = f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{test_db}"

    if raw_url.startswith("postgresql://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgresql://"):]

    parsed = make_url(raw_url)
    db_name = parsed.database or ""
    if not db_name.endswith("_test"):
        raise RuntimeError(
            f"TRAVA DE SEGURANÇA (ADR-008): Banco de testes deve terminar com '_test'. Recebido: {db_name!r}"
        )
    return raw_url


def _ensure_test_database_exists(test_url: str) -> None:
    parsed = make_url(test_url)
    db_name = parsed.database or ""

    # 1. Tenta conectar diretamente primeiro (tolera CI onde o banco _test já vem pré-criado sem CREATEDB)
    probe_engine = create_engine(test_url)
    try:
        with probe_engine.connect() as conn:
            conn.execute(text("SELECT 1;"))
        return
    except Exception as exc:
        msg = str(exc).lower()
        # No Windows em PT-BR, psycopg2 pode lançar UnicodeDecodeError (0xe3 = 'ã' em "não existe")
        is_missing_db = (
            "does not exist" in msg
            or "não existe" in msg
            or isinstance(exc, UnicodeDecodeError)
            or "codec can't decode" in msg
        )
        if not is_missing_db:
            raise RuntimeError(
                f"Falha ao conectar ao banco de testes PostgreSQL ({db_name}): {exc}"
            ) from exc
    finally:
        probe_engine.dispose()

    # 2. Banco ausente: cria via banco administrativo 'postgres' em modo AUTOCOMMIT
    if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
        raise RuntimeError(f"Nome inválido para criação automática de banco de testes: {db_name!r}")

    admin_url = parsed.set(database="postgres").render_as_string(hide_password=False)
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :db_name"),
                {"db_name": db_name},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    except Exception as exc:
        raise RuntimeError(
            f"Não foi possível criar automaticamente o banco de testes '{db_name}'. "
            f"Crie manualmente ou conceda permissão CREATEDB. Erro: {exc}"
        ) from exc
    finally:
        admin_engine.dispose()


_TEST_DATABASE_URL = _build_test_database_url()
_ensure_test_database_exists(_TEST_DATABASE_URL)

os.environ["ENVIRONMENT"] = "test"
os.environ["AUTO_MIGRATE"] = "true"
os.environ["DATABASE_URL"] = _TEST_DATABASE_URL

import pytest
from backend.database import run_migrations
from reset_ambiente import reset_ambiente


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Garante migração Alembic atualizada e estado inicial limpo no início e término da suíte."""
    run_migrations(_TEST_DATABASE_URL)
    reset_ambiente()
    yield
    reset_ambiente()


@pytest.fixture
def clean_environment():
    """Garante isolamento hermético com setup e teardown limpo para testes com mutação de estado sensível."""
    reset_ambiente()
    yield
    reset_ambiente()
