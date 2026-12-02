"""
Ticket 14 / TASK-056: Teste Unitário da CLI Canônica de Governança GitHub (tools/gh_issues.py)
(Spec 010 & AGENTS.md §3)

Valida o funcionamento determinístico da CLI de governança GitHub:
- Parser de argumentos e subcomandos (status, list, create, close, --json)
- Mecanismo de resolução de token (ambiente GITHUB_TOKEN ou git credential fill)
- Higienização de .scratch/ (ausência de scripts executáveis dispersos)
"""

import io
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from scripts import gh_issues


def test_get_token_prioriza_ambiente(monkeypatch):
    """Garante que a variável de ambiente GITHUB_TOKEN tem precedência se definida."""
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_mock_token_12345")
    token = gh_issues.get_token()
    assert token == "ghp_mock_token_12345"


def test_get_token_via_git_credential(monkeypatch):
    """Valida extração segura do token via git credential helper quando GITHUB_TOKEN está ausente."""
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    fake_output = b"protocol=https\nhost=github.com\nusername=git\npassword=ghp_credential_helper_987\n"
    mock_run = MagicMock(return_value=subprocess.CompletedProcess(args=[], returncode=0, stdout=fake_output))

    with patch("subprocess.run", mock_run):
        token = gh_issues.get_token()
        assert token == "ghp_credential_helper_987"
        mock_run.assert_called_once()


def test_get_token_falha_quando_credencial_ausente(monkeypatch):
    """Valida tratamento de erro com mensagem clara quando não há credencial disponível."""
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)

    mock_run = MagicMock(side_effect=subprocess.CalledProcessError(1, ["git"]))
    with patch("subprocess.run", mock_run):
        with pytest.raises(RuntimeError) as exc_info:
            gh_issues.get_token()
        assert "Falha ao obter credenciais" in str(exc_info.value)


def test_api_request_executa_requisicao_autenticada():
    """Valida cabeçalhos e decodificação JSON do api_request."""
    fake_json = {"number": 52, "title": "TASK-052", "state": "closed"}
    fake_resp = MagicMock()
    fake_resp.read.return_value = json.dumps(fake_json).encode("utf-8")
    fake_resp.__enter__.return_value = fake_resp
    fake_resp.__exit__.return_value = None

    with patch.object(gh_issues, "get_token", return_value="ghp_test_token"):
        with patch("urllib.request.urlopen", return_value=fake_resp) as mock_urlopen:
            res = gh_issues.api_request("GET", "/issues/52")
            assert res["number"] == 52
            assert res["state"] == "closed"

            # Inspeciona a Request montada
            req = mock_urlopen.call_args[0][0]
            assert req.get_header("Authorization") == "Bearer ghp_test_token"
            assert req.get_header("User-agent") == "Kairos-Governance-Tool"


def test_cmd_status_humano(capsys):
    """Valida saída formatada amigável para humanos do comando status."""
    fake_issue = {
        "number": 52,
        "title": "TASK-052: Guardrail",
        "state": "closed",
        "user": {"login": "victor"},
        "labels": [{"name": "governance"}],
        "html_url": "https://github.com/test/52",
        "body": "Descrição da tarefa",
    }

    with patch.object(gh_issues, "api_request", return_value=fake_issue):
        code = gh_issues.main(["status", "52"])
        assert code == 0

        out = capsys.readouterr().out
        assert "Issue #52: TASK-052: Guardrail [CLOSED]" in out
        assert "Autor: victor" in out
        assert "Labels: governance" in out
        assert "Descrição da tarefa" in out


def test_cmd_status_json(capsys):
    """Valida saída estruturada JSON do comando status --json."""
    fake_issue = {"number": 52, "title": "TASK-052", "state": "closed"}

    with patch.object(gh_issues, "api_request", return_value=fake_issue):
        code = gh_issues.main(["status", "52", "--json"])
        assert code == 0

        out = capsys.readouterr().out
        parsed = json.loads(out)
        assert parsed["number"] == 52
        assert parsed["state"] == "closed"


def test_cmd_list(capsys):
    """Valida listagem de issues."""
    fake_list = [
        {"number": 53, "title": "TASK-053", "state": "closed"},
        {"number": 54, "title": "TASK-054", "state": "closed"},
    ]

    with patch.object(gh_issues, "api_request", return_value=fake_list):
        code = gh_issues.main(["list", "--limit", "2"])
        assert code == 0

        out = capsys.readouterr().out
        assert "#53: TASK-053 [closed]" in out
        assert "#54: TASK-054 [closed]" in out


def test_cmd_create(capsys):
    """Valida criação de issue via CLI."""
    fake_created = {"number": 57, "title": "TASK-057: Nova Feature", "html_url": "https://github.com/test/57"}

    with patch.object(gh_issues, "api_request", return_value=fake_created) as mock_api:
        code = gh_issues.main(["create", "--title", "TASK-057: Nova Feature", "--body", "Detalhes"])
        assert code == 0

        mock_api.assert_called_once_with(
            "POST",
            "/issues",
            data={"title": "TASK-057: Nova Feature", "body": "Detalhes"},
            repo=gh_issues.DEFAULT_REPO,
        )
        out = capsys.readouterr().out
        assert "Created #57: TASK-057: Nova Feature" in out


def test_cmd_close(capsys):
    """Valida fechamento de issue via CLI."""
    fake_closed = {"number": 56, "title": "TASK-056", "state": "closed"}

    with patch.object(gh_issues, "api_request", return_value=fake_closed) as mock_api:
        code = gh_issues.main(["close", "56"])
        assert code == 0

        mock_api.assert_called_once_with(
            "PATCH",
            "/issues/56",
            data={"state": "closed"},
            repo=gh_issues.DEFAULT_REPO,
        )
        out = capsys.readouterr().out
        assert "Closed #56: TASK-056" in out


def test_scratch_livre_de_scripts_python():
    """
    Critério de Aceite 2 da TASK-056:
    Garante que .scratch/ não contenha scripts Python (.py) dispersos ou versionados.
    """
    repo_root = Path(__file__).resolve().parent.parent
    scratch_dir = repo_root / ".scratch"

    if scratch_dir.exists():
        py_files = list(scratch_dir.glob("**/*.py"))
        assert len(py_files) == 0, f"Scripts Python encontrados em .scratch/: {[str(f) for f in py_files]}"
