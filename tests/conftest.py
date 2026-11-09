import os

# Forçar ambiente de testes hermético com SQLite se não previamente injetado
if "DATABASE_URL" not in os.environ:
    os.environ["ENVIRONMENT"] = "test"
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from backend.database import init_db
from reset_ambiente import reset_ambiente


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    """Garante a inicialização do schema e estado inicial limpo no início da suíte de testes."""
    init_db()
    reset_ambiente()
