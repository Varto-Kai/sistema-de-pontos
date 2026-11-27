# -*- coding: utf-8 -*-
"""
TASK-073 / TASK-138: Testes Automatizados para o Ambiente de Demonstração Executiva
- Registro exclusivo do roteador /api/demo em ENVIRONMENT=development (fail-closed)
- Exigência de autenticação e perfil admin nas rotas destrutivas (/reset e /run-tests)
- Validação do Manifesto de Saúde e Integridade (/api/demo/health-manifest)
- Restauração Idempotente do Cenário Fictício (/api/demo/reset)
- Disparo Assíncrono de Verificação de Testes (/api/demo/run-tests)
- Configuração padrão segura (production) no docker-compose.yml
"""

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
import backend.routers.demo as demo_module
from backend.seeds.seed_demo_executivo import executar_seed_demo
from reset_ambiente import reset_ambiente


@pytest.fixture(scope="module", autouse=True)
def restore_pristine_after_demo_tests():
    yield
    reset_ambiente()


@pytest.fixture
def dev_client(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    return TestClient(create_app())


def _login_headers(client: TestClient, email: str, senha: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert res.status_code == 200, f"Falha no login de {email}: {res.text}"
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.mark.parametrize("env_value", [None, "", "production", "staging", "test"])
def test_demo_router_not_registered_outside_development(monkeypatch, env_value):
    """Garante que o roteador /api/demo só é montado quando ENVIRONMENT=development."""
    if env_value is None:
        monkeypatch.delenv("ENVIRONMENT", raising=False)
    else:
        monkeypatch.setenv("ENVIRONMENT", env_value)

    client = TestClient(create_app())
    assert client.get("/api/demo/health-manifest").status_code == 404
    assert client.post("/api/demo/reset").status_code == 404
    assert client.post("/api/demo/run-tests").status_code == 404


def test_demo_health_manifest_endpoint(dev_client):
    """Garante que o manifesto de saúde retorne 132 testes validados e status healthy em development."""
    res = dev_client.get("/api/demo/health-manifest")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["tests_passed"] >= 132
    assert data["tests_failed"] == 0
    assert "Portaria MTP nº 671/2021" in data["compliance"]


def test_demo_destructive_endpoints_require_login(dev_client):
    """Garante que /api/demo/reset e /api/demo/run-tests rejeitem chamadas sem autenticação (401)."""
    assert dev_client.post("/api/demo/reset").status_code == 401
    assert dev_client.post("/api/demo/run-tests").status_code == 401


@pytest.mark.parametrize(
    "email,senha",
    [
        ("colaborador@tangerino.com.br", "colab123"),
        ("gestor@tangerino.com.br", "gestor123"),
    ],
)
def test_demo_destructive_endpoints_require_admin_role(dev_client, email, senha):
    """Garante que perfis não-admin recebam 403 nas rotas destrutivas de demo."""
    headers = _login_headers(dev_client, email, senha)
    assert dev_client.post("/api/demo/reset", headers=headers).status_code == 403
    assert dev_client.post("/api/demo/run-tests", headers=headers).status_code == 403


def test_demo_reset_endpoint_as_admin(dev_client):
    """Garante que apenas admin em development possa restaurar a Vanguarda Logística."""
    headers = _login_headers(dev_client, "admin@tangerino.com.br", "admin123")
    res = dev_client.post("/api/demo/reset", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert data["empresa"] == "Vanguarda Operações & Soluções Logísticas S/A"
    assert data["colaboradores_total"] == 15
    assert data["ajustes_pendentes"] == 2
    assert data["ajustes_aprovados"] == 3
    assert data["marcacoes_geradas"] > 0
    assert data["tempo_execucao_ms"] > 0


def test_demo_seeder_direct_execution():
    """Valida a execução direta do seeder executivo e a integridade dos dados gerados."""
    resultado = executar_seed_demo()
    assert resultado["status"] == "success"
    assert resultado["colaboradores_total"] == 15
    assert resultado["ajustes_pendentes"] == 2
    assert resultado["ajustes_aprovados"] == 3


def test_demo_run_tests_endpoint_as_admin(dev_client, monkeypatch):
    """Garante que admin em development consiga enfileirar a execução da suíte de testes."""
    chamadas = []

    def fake_bg():
        chamadas.append(True)

    monkeypatch.setattr(demo_module, "_executar_suite_testes_background", fake_bg)
    headers = _login_headers(dev_client, "admin@tangerino.com.br", "admin123")
    res = dev_client.post("/api/demo/run-tests", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "queued"
    assert len(chamadas) == 1


def test_lucas_silva_demo_credentials_auth(dev_client):
    """TASK-091: Valida que as credenciais do perfil demo Lucas Silva da LoginPage autenticam com sucesso."""
    res = dev_client.post("/api/auth/login", json={"email": "lucas.silva@vanguardalog.com.br", "senha": "demo123"})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["usuario"]["email"] == "lucas.silva@vanguardalog.com.br"
    assert data["usuario"]["role"] == "colaborador"
    assert data["usuario"]["colaborador_id"] == 4
    assert data["usuario"]["colaborador_nome"] == "Lucas Silva"


@pytest.mark.parametrize("runtime_env", ["production", None])
def test_demo_endpoints_blocked_in_non_development_runtime(dev_client, monkeypatch, runtime_env):
    """Defesa em profundidade: mesmo com roteador montado e admin autenticado, bloqueia fora de development."""
    headers = _login_headers(dev_client, "admin@tangerino.com.br", "admin123")
    if runtime_env is None:
        monkeypatch.delenv("ENVIRONMENT", raising=False)
    else:
        monkeypatch.setenv("ENVIRONMENT", runtime_env)

    res_reset = dev_client.post("/api/demo/reset", headers=headers)
    assert res_reset.status_code == 403
    assert "apenas em ambiente de desenvolvimento" in res_reset.json()["detail"]

    res_run = dev_client.post("/api/demo/run-tests", headers=headers)
    assert res_run.status_code == 403
    assert "apenas em ambiente de desenvolvimento" in res_run.json()["detail"]


def test_docker_compose_defines_production_default_environment():
    """Garante que o docker-compose.yml defina ENVIRONMENT com padrão seguro de produção e repasse TANGERINO_SECRET_KEY."""
    compose_text = Path("docker-compose.yml").read_text(encoding="utf-8")
    assert "ENVIRONMENT: ${ENVIRONMENT:-production}" in compose_text
    assert "TANGERINO_SECRET_KEY: ${TANGERINO_SECRET_KEY:?" in compose_text
    assert "JWT_SECRET" not in compose_text
