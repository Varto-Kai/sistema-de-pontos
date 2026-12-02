# Tarefas Executáveis: Consolidação do Frontend Único React 19

- **Issue:** [#55](https://github.com/Varto-Kai/sistema-de-pontos/issues/55)
- **Status:** Concluído

---

- [x] **Task 1: Correção de Tipagem & Compilação do Frontend**
  - [x] 1.1 Corrigir cast de `BufferSource` em `frontend/src/core/offline/offline-crypto.ts`.
  - [x] 1.2 Remover import não utilizado em `frontend/src/features/admin/pages/AuditCompliancePage.tsx`.
  - [x] 1.3 Alinhar variantes de Badge para `"emerald"` em `TimesheetPage.tsx` e `ManagerDashboardPage.tsx`.
  - [x] 1.4 Executar `npm run build` gerando `frontend/dist/`.

- [x] **Task 2: Eliminação do Código Legado e Gitlink Órfão**
  - [x] 2.1 Remover gitlink órfão `sistema-de-pontos` via `git rm`.
  - [x] 2.2 Excluir `frontend/app.js`, `frontend/legacy/`, `frontend/mobile-card.html`.

- [x] **Task 3: Refatoração de `backend/main.py`**
  - [x] 3.1 Eliminar fallback para `frontend_legacy`.
  - [x] 3.2 Montar estritamente `frontend/dist` com verificação transparente.

- [x] **Task 4: Alinhamento de Testes e Validação Completa**
  - [x] 4.1 Ajustar testes de interface/E2E para validar o fluxo contra o frontend React consolidado.
  - [x] 4.2 Rodar suite completa (`pytest`) - 94/94 aprovados.
  - [x] 4.3 Rodar limpeza de banco (`reset_ambiente.py`).

- [x] **Task 5: Entrega & Governança**
  - [x] 5.1 Fazer commit com `closes #55`.
  - [x] 5.2 Realizar push e fechar Issue #55 no GitHub.
