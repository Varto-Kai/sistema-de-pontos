# Plano de Implementação: CLI de Governança GitHub & Tool Economy

## Referências
- **Spec:** [`specs/010-cli-governanca-github-tool-economy/spec.md`](spec.md)
- **Diretriz:** [`AGENTS.md`](../../AGENTS.md) §3
- **Issue:** [#56](https://github.com/Varto-Kai/sistema-de-pontos/issues/56)

---

## 1. Gates Pré-Implementação (Constituição)

### Simplicidade (Artigo VII)
- [x] Arquivo único executável em `tools/gh_issues.py` usando apenas Python stdlib (`urllib.request`, `argparse`, `subprocess`, `json`).
- [x] Zero dependências externas no `requirements.txt`.

### CLI Interface Mandate (Artigo II)
- [x] Aceita argumentos via CLI (`status`, `list`, `create`, `close`).
- [x] Emite texto legível por humanos por padrão e formato JSON quando `--json` for fornecido.

### Anti-Abstração (Artigo VIII)
- [x] Comunicação direta com a API REST do GitHub v3 (`/repos/Varto-Kai/sistema-de-pontos/issues`).

---

## 2. Fases de Execução

### Fase 1: Implementação da CLI Canônica
- Criar `tools/gh_issues.py`:
  - `get_token()`: invoca `git credential fill` para extrair o token associado a `github.com`.
  - `api_request(method, path, data=None)`: executa requisições HTTPS para `https://api.github.com/repos/Varto-Kai/sistema-de-pontos`.
  - Comandos:
    - `cmd_status(args)`
    - `cmd_list(args)`
    - `cmd_create(args)`
    - `cmd_close(args)`
  - Configuração do `argparse.ArgumentParser` com subparsers e flags.

### Fase 2: Higienização de `.scratch/`
- Remover do Git:
  - `git rm .scratch/gh_sync.py`
  - `git rm .scratch/manage_issues.py`

### Fase 3: Atualização da Documentação
- Editar `docs/agents/issue-tracker.md`:
  - Documentar os comandos oficiais de `tools/gh_issues.py`.

### Fase 4: Testes Automatizados
- Criar `tests/test_ticket_14_tools_gh_issues.py`:
  - Testes unitários com mocks (`unittest.mock.patch`) para `get_token` e `urllib.request.urlopen`.
  - Testar cada subcomando: status, list, create, close e `--json`.
- Executar `python -m pytest tests/test_ticket_14_tools_gh_issues.py -v`.
- Executar `python tools/gh_issues.py status 52` em ambiente real.

### Fase 5: Governança Git & Fechamento da Issue
- Executar suíte completa (`pytest -q`) e `python reset_ambiente.py`.
- Commit com `closes #56`.
- Push para `origin/main`.
- Fechar Issue #56 via `python tools/gh_issues.py close 56`.
