import logging
import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection
from sqlalchemy.pool import QueuePool

load_dotenv()

_db_logger = logging.getLogger(__name__)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def resolve_database_url(url: Optional[str] = None) -> str:
    """Resolve e valida a URL do PostgreSQL a partir do ambiente (ADR-008)."""
    raw_url = (url or os.environ.get("DATABASE_URL") or "").strip()
    if not raw_url:
        pg_user = os.getenv("POSTGRES_USER", "postgres")
        pg_pass = os.getenv("POSTGRES_PASSWORD", "postgres")
        pg_host = os.getenv("POSTGRES_HOST", "localhost")
        pg_port = os.getenv("POSTGRES_PORT", "5432")
        pg_db = os.getenv("POSTGRES_DB", "kairos_ponto")
        raw_url = f"postgresql+psycopg2://{pg_user}:{pg_pass}@{pg_host}:{pg_port}/{pg_db}"

    if raw_url.startswith("postgresql://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgresql://"):]

    if not raw_url.startswith("postgresql"):
        raise RuntimeError(
            f"Configuração inválida (ADR-008): Kairós suporta exclusivamente PostgreSQL. Recebido: {raw_url!r}"
        )
    return raw_url


DATABASE_URL = resolve_database_url()

pool_size = int(os.getenv("DB_POOL_SIZE", "5"))
max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "10"))
pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "1800"))

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=pool_size,
    max_overflow=max_overflow,
    pool_timeout=pool_timeout,
    pool_recycle=pool_recycle,
    pool_pre_ping=True,
    connect_args={"options": "-c lock_timeout=3000 -c statement_timeout=5000"},
    future=True,
)


def _load_alembic():
    """Importa `alembic` do site-packages mesmo quando o diretório local `alembic/` está no sys.path."""
    existing = sys.modules.get("alembic")
    if existing is not None and not getattr(existing, "__file__", None):
        sys.modules.pop("alembic", None)
    root_resolved = str(_PROJECT_ROOT.resolve())
    saved_path = list(sys.path)
    try:
        sys.path = [p for p in saved_path if p not in ("", ".") and str(Path(p).resolve()) != root_resolved]
        from alembic import command as alembic_command
        from alembic.config import Config as AlembicConfig
        return alembic_command, AlembicConfig
    finally:
        sys.path = saved_path


def run_migrations(database_url: Optional[str] = None) -> None:
    """Executa `alembic upgrade head` de forma explícita e fail-fast."""
    alembic_command, AlembicConfig = _load_alembic()
    target_url = resolve_database_url(database_url or DATABASE_URL)
    cfg = AlembicConfig(str(_PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(_PROJECT_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", target_url.replace("%", "%%"))
    alembic_command.upgrade(cfg, "head")


def maybe_auto_migrate(database_url: Optional[str] = None) -> bool:
    """
    Executa migrações no startup apenas se AUTO_MIGRATE=true E ENVIRONMENT != 'production'.
    Padrão fail-safe: AUTO_MIGRATE=false.
    """
    auto_migrate = os.getenv("AUTO_MIGRATE", "false").strip().lower() == "true"
    current_env = os.getenv("ENVIRONMENT", "development").strip().lower()

    if not auto_migrate:
        return False

    if current_env == "production":
        _db_logger.critical(
            "AUTO_MIGRATE=true ignorado em ENVIRONMENT=production (ADR-008). "
            "Migrações em produção devem ocorrer via entrypoint/pre-deploy (`alembic upgrade head`)."
        )
        return False

    run_migrations(database_url=database_url)
    return True


def get_connection() -> Connection:
    """Obtém uma conexão transacional nativa via SQLAlchemy Engine conectada ao PostgreSQL."""
    return engine.connect()


get_db_connection = get_connection
