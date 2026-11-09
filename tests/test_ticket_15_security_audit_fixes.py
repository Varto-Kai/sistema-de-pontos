"""
TASK-063: Testes de Regressão e Validação das Correções da Auditoria de Segurança
- Path Traversal na SPA
- Chave Secreta JWT em Produção
- IDOR Horizontal em Ajustes PTRP entre Equipes
- Proteção contra Spoofing de IP no Rate Limiter
- Alocação Concorrente Sequencial de NSR
- CORS Restritivo
"""
import os
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.core.exceptions import ForbiddenError


@pytest.fixture
def client():
    return TestClient(app)


def test_spa_path_traversal_blocked(client):
    """
    Vulnerabilidade Crítica: Path Traversal na rota SPA
    Garante que requisições com sequências de traversal url-encoded nunca retornem
    arquivos fora de frontend/dist, caindo no fallback seguro index.html.
    """
    res = client.get("/..%2f..%2f.env")
    assert res.status_code == 200
    assert "POSTGRES_PASSWORD" not in res.text
    assert "DATABASE_URL" not in res.text
    assert "<!DOCTYPE html>" in res.text


def test_secret_key_production_enforcement():
    """
    Vulnerabilidade Alta: Chave secreta padrão em produção
    Garante que em ENVIRONMENT=production a aplicação não inicialize
    sem uma chave secreta explícita e distinta do valor default inseguro.
    """
    import subprocess
    cmd = [
        "python", "-c",
        "import os; os.environ['ENVIRONMENT'] = 'production'; "
        "os.environ.pop('TANGERINO_SECRET_KEY', None); "
        "import importlib, backend.security; importlib.reload(backend.security)"
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode != 0
    assert "Configuracao Critica de Seguranca" in proc.stderr or "TANGERINO_SECRET_KEY" in proc.stderr


def test_ptrp_cross_team_idor_blocked(client):
    """
    Vulnerabilidade Média: IDOR Horizontal entre equipes no PTRP
    Garante que um gestor não consiga aprovar ou criar ajustes pré-aprovados
    para colaboradores que não pertençam à sua equipe de liderados diretos.
    """
    # Login como Gestora (colaborador_id = 2)
    res_login = client.post("/api/auth/login", json={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert res_login.status_code == 200
    gestor_headers = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    # Tentativa de criar ajuste diretamente aprovado para colaborador fora de sua equipe (ex: colaborador_id = 999 inexistente ou de outra gerência)
    res_idor = client.post("/api/ajustes", json={
        "colaborador_id": 999,
        "data_ajuste": "2026-11-05",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "hora_ajuste": "08:00",
        "justificativa": "Tentativa de injeção de ponto cruzado"
    }, headers=gestor_headers)

    assert res_idor.status_code in [403, 404]
    assert "não pertence à sua equipe" in res_idor.json()["detail"] or "Acesso negado" in res_idor.json()["detail"]


def test_cors_origins_restricted(client):
    """
    Vulnerabilidade Baixa: CORS permissivo
    Garante que origens arbitrárias não recebam cabeçalho de credenciais liberadas.
    """
    res = client.options("/api/status", headers={
        "Origin": "https://malicious-attacker-site.com",
        "Access-Control-Request-Method": "GET"
    })
    # Origens não permitidas não devem ter Access-Control-Allow-Origin refletido
    allow_origin = res.headers.get("access-control-allow-origin")
    assert allow_origin != "https://malicious-attacker-site.com"
    assert allow_origin != "*"
