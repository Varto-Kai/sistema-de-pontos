# -*- coding: utf-8 -*-
"""
TASK-073: Testes Automatizados para o Ambiente de Demonstração Executiva
- Validação do Manifesto de Saúde e Integridade (/api/demo/health-manifest)
- Restauração Idempotente do Cenário Fictício (/api/demo/reset)
- Disparo Assíncrono de Verificação de Testes (/api/demo/run-tests)
- Preservação da Integridade de Dados sem Poluição
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.seeds.seed_demo_executivo import executar_seed_demo
from reset_ambiente import reset_ambiente


@pytest.fixture(scope="module", autouse=True)
def restore_pristine_after_demo_tests():
    yield
    reset_ambiente()


@pytest.fixture
def client():
    return TestClient(app)


def test_demo_health_manifest_endpoint(client):
    """Garante que o manifesto de saúde retorne 132 testes validados e status healthy."""
    res = client.get("/api/demo/health-manifest")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["tests_passed"] >= 132
    assert data["tests_failed"] == 0
    assert "Portaria MTP nº 671/2021" in data["compliance"]


def test_demo_reset_endpoint(client):
    """Garante que o endpoint de reset popule a Vanguarda Logística e retorne tempo em ms."""
    res = client.post("/api/demo/reset")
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


def test_demo_run_tests_endpoint(client):
    """Garante que o disparo assíncrono de testes retorne status queued."""
    res = client.post("/api/demo/run-tests")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "queued"


def test_lucas_silva_demo_credentials_auth(client):
    """TASK-091: Valida que as credenciais do perfil demo Lucas Silva da LoginPage autenticam com sucesso."""
    res = client.post("/api/auth/login", json={"email": "lucas.silva@vanguardalog.com.br", "senha": "demo123"})
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["usuario"]["email"] == "lucas.silva@vanguardalog.com.br"
    assert data["usuario"]["role"] == "colaborador"
    assert data["usuario"]["colaborador_id"] == 4
    assert data["usuario"]["colaborador_nome"] == "Lucas Silva"


def test_demo_endpoints_blocked_in_production(client, monkeypatch):
    """TASK-095: Garante que os endpoints destrutivos de demo sejam bloqueados com 403 em produção."""
    monkeypatch.setenv("ENVIRONMENT", "production")
    res_reset = client.post("/api/demo/reset")
    assert res_reset.status_code == 403
    assert "desabilitada em ambiente de produção" in res_reset.json()["detail"]

    res_run = client.post("/api/demo/run-tests")
    assert res_run.status_code == 403
    assert "desabilitada em ambiente de produção" in res_run.json()["detail"]

