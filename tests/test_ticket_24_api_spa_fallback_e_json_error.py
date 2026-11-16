"""
Testes de Regressão e Validação da Arquitetura: TASK-107 (Issue #108).
Garante que o fallback SPA em backend/main.py não mascare erros de rotas /api/*
como páginas HTML com status 200, prevenindo falhas de 'JSON.parse: unexpected character'.
"""
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def colab_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha no login colab: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_api_fallback_inexistente_retorna_404_json(client):
    """
    TASK-107: Rotas não mapeadas sob o prefixo /api/ DEVEM retornar HTTP 404 em JSON,
    e NUNCA cair no serve_spa retornando index.html com HTTP 200.
    """
    res = client.get("/api/rota_inexistente_qualquer")
    assert res.status_code == 404
    assert "application/json" in res.headers.get("content-type", "")
    data = res.json()
    assert "detail" in data
    assert "Rota de API não encontrada" in data["detail"]
    assert not res.text.strip().startswith("<!DOCTYPE")


def test_spa_fallback_ui_retorna_200_html(client):
    """
    TASK-107: Rotas de navegação do frontend SPA (/espelho, /dashboard, etc.)
    devem continuar sendo servidas pelo serve_spa retornando o index.html com status 200.
    """
    frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist" / "index.html"
    if frontend_dist.exists():
        res = client.get("/espelho")
        assert res.status_code == 200
        assert "text/html" in res.headers.get("content-type", "")
        assert "<!DOCTYPE html>" in res.text or "<html" in res.text


def test_tratamento_colaborador_periodo_retorna_200_json(client, colab_headers):
    """
    TASK-107 / TASK-104: Requisição GET /api/tratamento/{id}?mes_ano=... deve retornar 200 JSON
    com os dados da apuração diária da folha de ponto.
    """
    res = client.get("/api/tratamento/1?mes_ano=2026-11", headers=colab_headers)
    assert res.status_code == 200
    assert "application/json" in res.headers.get("content-type", "")
    data = res.json()
    assert "colaborador" in data
    assert "totais" in data
    assert "dias" in data
    assert data["mes_ano"] == "2026-11"


def test_tratamento_colaborador_mes_path_retorna_200_json(client, colab_headers):
    """
    TASK-107: Requisição legada/alternativa GET /api/tratamento/{id}/{mes_ano} deve continuar
    respondendo 200 JSON em conformidade com retrocompatibilidade.
    """
    res = client.get("/api/tratamento/1/2026-11", headers=colab_headers)
    assert res.status_code == 200
    assert "application/json" in res.headers.get("content-type", "")
    data = res.json()
    assert "colaborador" in data
    assert "totais" in data
    assert "dias" in data


def test_frontend_client_tratamento_defensivo_json():
    """
    TASK-107: Valida estaticamente que client.ts possui validação de Content-Type
    e proteção contra HTML retornado em rotas JSON.
    """
    client_ts_path = Path(__file__).resolve().parent.parent / "frontend" / "src" / "core" / "api" / "client.ts"
    assert client_ts_path.exists(), "frontend/src/core/api/client.ts não encontrado"
    content = client_ts_path.read_text(encoding="utf-8")
    assert "application/json" in content
    assert "HTML recebido em vez de JSON" in content
    assert "response.status === 204" in content
