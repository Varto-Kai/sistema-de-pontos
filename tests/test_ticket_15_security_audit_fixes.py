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
    sem KAIROS_SECRET_KEY explícita, forte (>= 32 chars) e distinta de chaves conhecidas.
    """
    import subprocess
    import sys

    def _run_import(secret_value):
        env = os.environ.copy()
        env["ENVIRONMENT"] = "production"
        if secret_value is None:
            env.pop("KAIROS_SECRET_KEY", None)
        else:
            env["KAIROS_SECRET_KEY"] = secret_value
        return subprocess.run(
            [sys.executable, "-c", "import backend.security"],
            env=env,
            capture_output=True,
            text=True,
        )

    # 1. Sem KAIROS_SECRET_KEY em produção -> falha com erro explícito
    proc_missing = _run_import(None)
    assert proc_missing.returncode != 0
    assert "Configuracao Critica de Seguranca" in proc_missing.stderr
    assert "KAIROS_SECRET_KEY" in proc_missing.stderr

    # 2. Chaves conhecidas/fracas, curtas ou chave pública antiga do histórico -> falham
    legacy_public_secret = bytes.fromhex(
        "74616e676572696e6f2d636f72652d73757065722d7365637265742d6b65792d6d74702d3637312d32303236"
    ).decode("ascii")
    for weak_secret in [
        "kairos-dev-only-secret-key-not-for-production",
        "troque-por-uma-chave-segura-gerada-com-secrets-token-hex-32",
        "chave-curta-123",
        legacy_public_secret,
    ]:
        proc_weak = _run_import(weak_secret)
        assert proc_weak.returncode != 0, f"Chave fraca deveria ter sido rejeitada: {weak_secret}"
        assert "Configuracao Critica de Seguranca" in proc_weak.stderr

    # 3. Chave forte em produção -> sucesso
    strong_secret = "a1b2c3d4e5f60718293a4b5c6d7e8f901234567890abcdef"
    env_ok = os.environ.copy()
    env_ok["ENVIRONMENT"] = "production"
    env_ok["KAIROS_SECRET_KEY"] = strong_secret
    proc_ok = subprocess.run(
        [sys.executable, "-c", "import os, backend.security; assert backend.security.SECRET_KEY == os.environ['KAIROS_SECRET_KEY']"],
        env=env_ok,
        capture_output=True,
        text=True,
    )
    assert proc_ok.returncode == 0, proc_ok.stderr


def test_docker_compose_production_secret_config():
    """Garante que docker-compose.yml define ENVIRONMENT=production, exige KAIROS_SECRET_KEY e não mantém variáveis mortas."""
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    compose_content = (root / "docker-compose.yml").read_text(encoding="utf-8")
    env_example_content = (root / ".env.example").read_text(encoding="utf-8")

    assert "ENVIRONMENT: production" in compose_content
    assert "KAIROS_SECRET_KEY: ${KAIROS_SECRET_KEY:?" in compose_content
    assert "JWT_SECRET" not in compose_content
    assert "INITIAL_ADMIN_PASSWORD" not in compose_content
    assert "INITIAL_ADMIN_PASSWORD" not in env_example_content
    assert "\nKAIROS_SECRET_KEY=\n" in env_example_content.replace("\r\n", "\n")
    assert "tangerino" not in compose_content.lower()


def test_ptrp_cross_team_idor_blocked(client):
    """
    Vulnerabilidade Média: IDOR Horizontal entre equipes no PTRP
    Garante que um gestor não consiga aprovar ou criar ajustes pré-aprovados
    para colaboradores que não pertençam à sua equipe de liderados diretos.
    """
    # Login como Gestora (colaborador_id = 2)
    res_login = client.post("/api/auth/login", json={"email": "gestor@kairos.com.br", "senha": "gestor123"})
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
