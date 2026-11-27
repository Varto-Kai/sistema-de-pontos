import pytest
from fastapi.testclient import TestClient
from pathlib import Path
from backend.main import app

@pytest.fixture
def client():
    return TestClient(app)


def test_etapa3_security_headers(client):
    """Garante que a API retorna os headers HTTP defensivos de segurança (TASK-099)."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"


def test_etapa3_healthcheck_endpoint(client):
    """Garante funcionamento do endpoint /api/health para sondagem do Docker (TASK-099)."""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["app"] == "Kairós"
    assert "MTP nº 671/2021" in data["compliance"]


def test_etapa3_rate_limiting_login(client):
    """Valida que tentativas excessivas no login disparam HTTP 429 (TASK-099)."""
    bloqueado = False
    for _ in range(10):
        resp = client.post("/api/auth/login", json={"email": "attacker@teste.com", "senha": "wrong"})
        if resp.status_code == 429:
            bloqueado = True
            detail = resp.json().get("detail", "").lower()
            assert "bloqueado" in detail or "requisições" in detail or "limite" in detail
            break

    assert bloqueado, "Deveria ter disparado HTTP 429 após tentativas repetidas"


def test_etapa3_arquivos_docker_existem_e_configurados():
    """Valida a existência e integridade dos arquivos de infraestrutura Docker (TASK-099)."""
    root_dockerfile = Path("Dockerfile")
    frontend_dockerfile = Path("frontend/Dockerfile")
    nginx_conf = Path("frontend/nginx.conf")
    docker_compose = Path("docker-compose.yml")
    env_example = Path(".env.example")
    deploy_doc = Path("docs/DEPLOY_DOCKER.md")

    assert root_dockerfile.exists(), "Dockerfile backend não encontrado"
    assert frontend_dockerfile.exists(), "Dockerfile frontend não encontrado"
    assert nginx_conf.exists(), "nginx.conf não encontrado"
    assert docker_compose.exists(), "docker-compose.yml não encontrado"
    assert env_example.exists(), ".env.example não encontrado"
    assert deploy_doc.exists(), "DEPLOY_DOCKER.md não encontrado"

    dockerfile_text = root_dockerfile.read_text(encoding="utf-8")
    assert "COPY storage/" not in dockerfile_text
    assert "mkdir -p /app/storage" in dockerfile_text

    compose_text = docker_compose.read_text(encoding="utf-8")
    assert "image: postgres:16-alpine" in compose_text
    assert "kairos-backend" in compose_text
    assert "kairos-frontend" in compose_text
    assert "healthcheck:" in compose_text

    nginx_text = nginx_conf.read_text(encoding="utf-8")
    assert "proxy_pass http://backend:8000/api/;" in nginx_text
    assert "try_files $uri $uri/ /index.html;" in nginx_text
