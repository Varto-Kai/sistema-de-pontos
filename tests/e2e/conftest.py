import os
import uuid
import base64
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection
from backend.security import SecurityEngine
from reset_ambiente import reset_ambiente


@pytest.fixture(scope="session", autouse=True)
def setup_pristine_environment():
    """Garante que a suíte execute sobre um banco limpo de fábrica."""
    reset_ambiente()
    yield
    reset_ambiente()


@pytest.fixture
def client():
    """Instância do TestClient conectado ao FastAPI."""
    return TestClient(app)


@pytest.fixture
def colab_token(client):
    """Token JWT de colaborador padrão (Victor Lacerda, ID 1)."""
    res = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"}
    )
    assert res.status_code == 200, f"Falha login colaborador: {res.text}"
    return res.json()["access_token"]


@pytest.fixture
def gestor_token(client):
    """Token JWT de gestora padrão (Mariana Costa, ID 2)."""
    res = client.post(
        "/api/auth/login",
        json={"email": "gestor@tangerino.com.br", "senha": "gestor123"}
    )
    assert res.status_code == 200, f"Falha login gestor: {res.text}"
    return res.json()["access_token"]


@pytest.fixture
def admin_token(client):
    """Token JWT de administrador do sistema."""
    res = client.post(
        "/api/auth/login",
        json={"email": "admin@tangerino.com.br", "senha": "admin123"}
    )
    assert res.status_code == 200, f"Falha login admin: {res.text}"
    return res.json()["access_token"]


@pytest.fixture
def sede_coords():
    """Coordenadas oficiais da sede (Av. Paulista, 1000)."""
    return {
        "latitude": -23.561414,
        "longitude": -46.655881,
        "precisao_gps": 5.0
    }


def make_auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
