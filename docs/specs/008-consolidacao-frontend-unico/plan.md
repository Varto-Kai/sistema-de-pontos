# Plano de Implementação: Consolidação do Frontend Único React 19

## Referências
- **Spec:** [`specs/008-consolidacao-frontend-unico/spec.md`](spec.md)
- **ADR:** [`docs/adr/ADR-001-stack-tecnologica.md`](../../docs/adr/ADR-001-stack-tecnologica.md)
- **Issue:** [#55](https://github.com/Varto-Kai/sistema-de-pontos/issues/55)

---

## 1. Gates Pré-Implementação (Constituição)

### Simplicidade (Artigo VII)
- [x] Elimina 1 frontend inteiro redundante (~2.500 linhas de código legado apagadas).
- [x] Centraliza toda a UI na stack React 19 já ratificada no ADR-001.

### Anti-Abstração (Artigo VIII)
- [x] Utiliza o build padrão do Vite (`vite build`) e servidor estático nativo do FastAPI (`StaticFiles`).
- [x] Sem proxies intermediários ou fallbacks silenciosos.

### Testabilidade no Mais Alto Seam (Artigo IV & Matt Pocock Design)
- [x] Contratos da API FastAPI permanecem inalterados e validados por Pydantic v2.
- [x] Testes E2E executam contra o frontend oficial ou validam contratos de interface oficiais.

---

## 2. Fases de Execução

### Fase 1: Correção de Tipos e Build Vite (TypeScript 5.7+ / React 19)
- Ajustar conversão de buffer em `src/core/offline/offline-crypto.ts` (`BufferSource`).
- Remover import não utilizado `Database` em `src/features/admin/pages/AuditCompliancePage.tsx`.
- Corrigir prop de cor do `Badge` de `"green"` para `"emerald"` em `TimesheetPage.tsx` e `ManagerDashboardPage.tsx`.
- Executar `npm run build` e gerar `frontend/dist/`.

### Fase 2: Limpeza do Repositório Git
- Remover do índice Git o gitlink órfão: `git rm sistema-de-pontos`.
- Remover arquivos legados:
  - `git rm frontend/app.js`
  - `git rm -r frontend/legacy/`
  - `git rm frontend/mobile-card.html`

### Fase 3: Refatoração do Montador Estático no Backend
- Modificar `backend/main.py`:
  - Remover busca por `frontend_legacy`.
  - Apontar estritamente para `frontend_dist`. Se existir, monta `StaticFiles(directory=frontend_dist, html=True)`.
  - Caso contrário, servir mensagem informativa clara sem degradar silenciosamente.

### Fase 4: Adequação da Suíte de Testes
- Atualizar `tests/test_e2e_ponto_interface.py` e `tests/test_ponto_justificativa_atraso.py`:
  - Adaptar para que os testes de interface rodem sobre os seletores da SPA React 19 montada via `frontend/dist` ou adaptadores correspondentes.
- Executar `pytest` para confirmar 100% verde.
- Executar `python reset_ambiente.py`.

### Fase 5: Governança Git & Fechamento de Issue
- Commit com mensagem no padrão: `feat(frontend): consolida React 19 (ADR-001), remove codigo legado e gitlink orfao (closes #55)`.
- Push para `origin/main`.
- Fechar Issue #55 no GitHub.

