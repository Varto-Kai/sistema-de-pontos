# Tarefas Executáveis: Guardrail Estático de Segurança (ADR-004)

- **Issue:** [#54](https://github.com/Varto-Kai/sistema-de-pontos/issues/54)
- **Status:** Concluído

---

- [x] **Task 1: Verificação dos Contratos de Armazenamento do Frontend**
  - [x] 1.1 Inspecionar `frontend/src/core/store/offline-queue-store.ts` e `frontend/src/core/auth/auth-store.ts`.
  - [x] 1.2 Garantir que nenhuma interface ou objeto persistido possua campo `senha` ou `password`.

- [x] **Task 2: Construção da Suíte de Teste Estático**
  - [x] 2.1 Criar `tests/test_ticket_13_seguranca_storage_senha_claro.py`.
  - [x] 2.2 Implementar detector estático de chamadas `setItem` e atribuições indexadas com chaves/valores de credenciais.
  - [x] 2.3 Implementar teste sintético de regressão (garantindo que o detector falha caso código vulnerável seja injetado).
  - [x] 2.4 Executar varredura contra `frontend/` e assegurar que passa 100%.

- [x] **Task 3: Validação Completa da Suíte**
  - [x] 3.1 Executar `pytest tests/test_ticket_13_seguranca_storage_senha_claro.py -v` (5/5 aprovados).
  - [x] 3.2 Executar suíte completa do projeto (`pytest -q`) (99/99 aprovados).
  - [x] 3.3 Executar `python reset_ambiente.py`.

- [x] **Task 4: Governança Git & GitHub Issue**
  - [x] 4.1 Fazer commit com `closes #54`.
  - [x] 4.2 Realizar push e fechar Issue #54 no GitHub.
