"""
TASK-052: Guardrail de Governança Git (hook commit-msg).
Valida o regex do hook e sua execução real via `git commit` em repositório temporário.
"""
import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = ROOT / ".githooks"

_spec = importlib.util.spec_from_file_location("commit_msg_check", HOOKS_DIR / "commit_msg_check.py")
commit_msg_check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(commit_msg_check)


@pytest.mark.parametrize("mensagem", [
    "fix(ponto): corrige alerta (closes #51)",
    "feat: nova tela\n\nRefs #52",
    "chore: limpeza (refs #39, #40)",
    "fix: ajuste fixes #7",
    "docs: atualiza readme resolves #12",
    "Merge pull request #47 from Varto-Kai/fix_login_screen",
    "Merge branch 'main' into feature",
    'Revert "feat: algo"',
    "fixup! feat: algo",
])
def test_mensagens_aceitas(mensagem):
    assert commit_msg_check.mensagem_valida(mensagem) is True


@pytest.mark.parametrize("mensagem", [
    "Update .gitignore to remove scratch entries",
    "chore: teste",
    "fix: issue 52 resolvida",
    "feat: algo #52",
    "",
    "# closes #52\n",
])
def test_mensagens_rejeitadas(mensagem):
    assert commit_msg_check.mensagem_valida(mensagem) is False


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


@pytest.mark.skipif(shutil.which("git") is None, reason="git indisponível")
def test_hook_bloqueia_commit_real(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "qa@kairos.local")
    _git(repo, "config", "user.name", "QA")
    shutil.copytree(HOOKS_DIR, repo / ".githooks")
    _git(repo, "config", "core.hooksPath", ".githooks")
    (repo / "a.txt").write_text("x", encoding="utf-8")
    _git(repo, "add", "a.txt")

    rejeitado = _git(repo, "commit", "-m", "chore: teste")
    assert rejeitado.returncode != 0
    assert "GOVERNAN" in rejeitado.stderr

    aceito = _git(repo, "commit", "-m", "chore: teste (refs #52)")
    assert aceito.returncode == 0, aceito.stderr

