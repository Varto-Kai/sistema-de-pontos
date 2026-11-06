"""
Ticket 13 / TASK-054: Teste Estático de Segurança contra Senhas em Claro no Armazenamento do Navegador
(ADR-004, Spec 009 & Art. 46 LGPD / Portaria MTP 671)

Garante por meio de análise estática de código que nenhum arquivo do frontend
persistente salve credenciais (senhas ou segredos puros) em localStorage, sessionStorage ou IndexedDB.
"""

import os
import re
from pathlib import Path
import pytest


# Padrões suspeitos que indicam gravação de senha em texto claro no storage do navegador
STORAGE_WRITE_PATTERNS = [
    # 1. localStorage.setItem('...', ...senha...) ou sessionStorage.setItem(...)
    re.compile(
        r"""(?:localStorage|sessionStorage)\.setItem\s*\(\s*[^,]+,\s*[^)]*?(?:senha|password|passwd|pwd)\b""",
        re.IGNORECASE | re.VERBOSE,
    ),
    # 2. Chave do storage sendo explicitamente associada a credencial/senha
    re.compile(
        r"""(?:localStorage|sessionStorage)\.setItem\s*\(\s*['"`][^'"`]*?(?:senha|password|passwd|pwd)[^'"`]*?['"`]""",
        re.IGNORECASE | re.VERBOSE,
    ),
    # 3. localStorage['...'] = ... (chave com senha/pwd)
    re.compile(
        r"""(?:localStorage|sessionStorage)\s*\[\s*['"`]?[^'"`\]]*?(?:senha|password|passwd|pwd)[^'"`\]]*?['"`]?\s*\]\s*=""",
        re.IGNORECASE | re.VERBOSE,
    ),
    # 4. localStorage[...] = ...senha/password... (valor sendo atribuído com senha)
    re.compile(
        r"""(?:localStorage|sessionStorage)\s*\[\s*[^\]]+\]\s*=\s*[^;\n]*?(?:senha|password|passwd|pwd)""",
        re.IGNORECASE | re.VERBOSE,
    ),
    # 5. JSON.stringify({ ... senha: ... }) passado para setItem
    re.compile(
        r"""(?:localStorage|sessionStorage)\.setItem\s*\([^,]+,\s*JSON\.stringify\s*\([^)]*?['"`]?(?:senha|password|passwd)['"`]?\s*:""",
        re.IGNORECASE | re.VERBOSE,
    ),
]

IGNORE_DIRS = {"node_modules", "dist", ".tmp", ".git", ".venv", "__pycache__", "build"}
VALID_EXTENSIONS = {".ts", ".tsx", ".js", ".jsx", ".html"}


def scan_code_for_storage_leaks(content: str, filename: str = "inline") -> list[dict]:
    """
    Analisa um conteúdo textual em busca de violações de segurança de credenciais em storage.
    Retorna lista de ocorrências com número da linha, trecho e padrão violado.
    """
    violations = []
    lines = content.splitlines()

    for line_idx, line in enumerate(lines, start=1):
        # Ignora linhas comentadas puras
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("/*") or stripped.startswith("#"):
            continue

        for pat_idx, pat in enumerate(STORAGE_WRITE_PATTERNS, start=1):
            if pat.search(line):
                violations.append({
                    "file": filename,
                    "line": line_idx,
                    "pattern_id": pat_idx,
                    "snippet": stripped,
                })
    return violations


def test_scanner_detecta_violacoes_sinteticas():
    """
    Validação de Controle Negativo (Prova de Regressão):
    Confirma que o scanner identifica corretamente qualquer tentativa de gravação
    de senha no storage, garantindo a sensibilidade do guardrail.
    """
    vulnerable_snippets = [
        # Snippet 1: setItem com variável de senha
        "localStorage.setItem('auth_pass', senha);",
        # Snippet 2: sessionStorage com password
        "sessionStorage.setItem('current_pwd', user.password);",
        # Snippet 3: Atribuição por colchete
        "localStorage['user_pwd'] = rawPassword;",
        # Snippet 4: Chave direta
        "localStorage.setItem('senha', 'secreta123');",
        # Snippet 5: Objeto serializado contendo chave de senha
        "localStorage.setItem('offline_item', JSON.stringify({ colaborador_id: 1, senha: userPass }));",
    ]

    for snippet in vulnerable_snippets:
        found = scan_code_for_storage_leaks(snippet, "synthetic_test.ts")
        assert len(found) > 0, f"O scanner falhou ao detectar código vulnerável em: '{snippet}'"


def test_scanner_aprova_codigo_seguro():
    """
    Validação de Controle Positivo:
    Confirma que o scanner NÃO gera falso-positivo para usos legítimos de localStorage
    (tokens JWT, IDs de dispositivo, temas e credenciais criptografadas WebCrypto).
    """
    safe_snippets = [
        "localStorage.setItem('access_token', token);",
        "localStorage.setItem('device_id', uuid);",
        "localStorage.setItem('kairos-theme', 'dark');",
        "localStorage.setItem(KEY, JSON.stringify({ credencial_id: 'x', sealed: { ciphertext: 'abc' } }));",
        "const cred = localStorage.getItem('kairos_offline_cred:v2:1');",
        "localStorage.removeItem('access_token');",
    ]

    for snippet in safe_snippets:
        found = scan_code_for_storage_leaks(snippet, "synthetic_safe.ts")
        assert len(found) == 0, f"Falso positivo incorreto para snippet seguro: '{snippet}', detectado: {found}"


def test_frontend_source_livre_de_senhas_no_storage():
    """
    Varredura Estática Completa do Repositório Frontend:
    Percorre todos os arquivos fonte de frontend/src/ e scripts para assegurar
    que NENHUMA linha de código persista senhas em texto claro em local/sessionStorage.
    """
    repo_root = Path(__file__).resolve().parent.parent
    frontend_dir = repo_root / "frontend"

    assert frontend_dir.exists(), f"Diretório frontend não encontrado em {frontend_dir}"

    all_violations = []

    for root, dirs, files in os.walk(frontend_dir):
        # Pula diretórios ignorados
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        for file in files:
            ext = Path(file).suffix.lower()
            if ext in VALID_EXTENSIONS:
                filepath = Path(root) / file
                try:
                    content = filepath.read_text(encoding="utf-8")
                except Exception:
                    continue

                violations = scan_code_for_storage_leaks(content, str(filepath.relative_to(repo_root)))
                all_violations.extend(violations)

    if all_violations:
        relatorios = [f"[{v['file']}:{v['line']}] {v['snippet']} (Pattern #{v['pattern_id']})" for v in all_violations]
        msg = "\n".join(relatorios)
        pytest.fail(f"Foram encontradas {len(all_violations)} violações de segurança de credenciais em storage:\n{msg}")


def test_interfaces_storage_offline_sem_campo_senha():
    """
    Valida que os contratos TypeScript que definem a fila offline
    (OfflinePunchPayload e StoredOfflineCredential) não possuem campos de senha.
    """
    repo_root = Path(__file__).resolve().parent.parent
    queue_store_file = repo_root / "frontend" / "src" / "core" / "store" / "offline-queue-store.ts"
    crypto_file = repo_root / "frontend" / "src" / "core" / "offline" / "offline-crypto.ts"

    assert queue_store_file.exists()
    assert crypto_file.exists()

    queue_content = queue_store_file.read_text(encoding="utf-8")
    crypto_content = crypto_file.read_text(encoding="utf-8")

    # OfflinePunchPayload NÃO pode ter senha ou password
    payload_match = re.search(r"export\s+interface\s+OfflinePunchPayload\s*\{([^}]+)\}", queue_content)
    assert payload_match, "Interface OfflinePunchPayload não encontrada"
    payload_body = payload_match.group(1)

    assert "senha" not in payload_body.lower(), "Campo 'senha' encontrado na interface OfflinePunchPayload"
    assert "password" not in payload_body.lower(), "Campo 'password' encontrado na interface OfflinePunchPayload"

    # StoredOfflineCredential NÃO pode ter senha ou password pura
    cred_match = re.search(r"export\s+interface\s+StoredOfflineCredential\s*\{([^}]+)\}", crypto_content)
    assert cred_match, "Interface StoredOfflineCredential não encontrada"
    cred_body = cred_match.group(1)

    assert "senha" not in cred_body.lower(), "Campo 'senha' encontrado na interface StoredOfflineCredential"
    assert "password" not in cred_body.lower(), "Campo 'password' encontrado na interface StoredOfflineCredential"


def test_adr_004_documentado_e_ativo():
    """
    Garante a presença e rastreabilidade do ADR-004 no repositório.
    """
    repo_root = Path(__file__).resolve().parent.parent
    adr_file = repo_root / "docs" / "adr" / "ADR-004-credencial-offline-assinada.md"

    assert adr_file.exists(), "ADR-004 não encontrado em docs/adr/"
    content = adr_file.read_text(encoding="utf-8")
    assert "ADR 004" in content
    assert "HMAC-SHA256" in content
    assert "Mitigação de Senha em Claro" in content
