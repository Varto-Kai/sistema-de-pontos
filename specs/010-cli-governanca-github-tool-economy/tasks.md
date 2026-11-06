# Tarefas Executáveis: CLI de Governança GitHub & Tool Economy

- **Issue:** [#56](https://github.com/Varto-Kai/sistema-de-pontos/issues/56)
- **Status:** Concluído

---

- [x] **Task 1: Criação da Ferramenta Canônica `tools/gh_issues.py`**
  - [x] 1.1 Implementar `tools/gh_issues.py` com `status`, `list`, `create`, `close` e `--json`.
  - [x] 1.2 Testar invocação manual: `python tools/gh_issues.py status 52`.

- [x] **Task 2: Higienização do Diretório `.scratch/`**
  - [x] 2.1 Remover `.scratch/gh_sync.py` e `.scratch/manage_issues.py` via `git rm`.

- [x] **Task 3: Atualização de Documentação**
  - [x] 3.1 Documentar uso do utilitário em `docs/agents/issue-tracker.md`.

- [x] **Task 4: Construção da Suíte de Testes Automatizados**
  - [x] 4.1 Criar `tests/test_ticket_14_tools_gh_issues.py` com mocks para requisições HTTPS e credenciais.
  - [x] 4.2 Validar passagem com 100% de cobertura funcional (10/10 testes aprovados).

- [x] **Task 5: Validação da Suíte Completa e Fechamento**
  - [x] 5.1 Rodar suíte completa `pytest -q` (109/109 aprovados).
  - [x] 5.2 Rodar `python reset_ambiente.py`.
  - [x] 5.3 Realizar commit com `closes #56` e push para `origin/main`.
  - [x] 5.4 Fechar Issue #56 via `tools/gh_issues.py`.
