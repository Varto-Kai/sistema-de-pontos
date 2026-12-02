# Plano de Implementação: Guardrail Estático de Segurança (ADR-004)

## Referências
- **Spec:** [`specs/009-guardrail-seguranca-senha-localstorage/spec.md`](spec.md)
- **ADR:** [`docs/adr/ADR-004-credencial-offline-assinada.md`](../../docs/adr/ADR-004-credencial-offline-assinada.md)
- **Issue:** [#54](https://github.com/Varto-Kai/sistema-de-pontos/issues/54)

---

## 1. Gates Pré-Implementação (Constituição)

### Simplicidade (Artigo VII)
- [x] O teste utiliza Python nativo (`pathlib`, `re`) sem introduzir novas dependências no `requirements.txt`.
- [x] Executa em milissegundos dentro da suíte existente do `pytest`.

### Anti-Abstração (Artigo VIII)
- [x] Varredura direta dos arquivos fontes de `frontend/` com exclusão canônica de `node_modules` e `dist`.
- [x] Detecção por expressões regulares robustas e análise de contexto de gravação.

### Highest Seam & Integração Real (Artigo IV)
- [x] Teste preventivo no nível de compilação/CI (Shift-Left Security).
- [x] Validação funcional em tempo de execução das interfaces de storage da store offline.

---

## 2. Fases de Execução

### Fase 1: Auditoria dos Modelos de Dados do Frontend
- Verificar `frontend/src/core/store/offline-queue-store.ts` e `frontend/src/core/auth/auth-store.ts`:
  - Confirmar ausência do campo `senha` nos contratos `OfflineSignedPunch` e `StoredOfflineCredential`.

### Fase 2: Implementação do Teste Estático
- Criar `tests/test_ticket_13_seguranca_storage_senha_claro.py`:
  - Varredor recursivo de arquivos `.ts`, `.tsx`, `.js`, `.jsx`, `.html` em `frontend/` (ignorando `dist` e `node_modules`).
  - Regex de detecção para:
    - `(?:localStorage|sessionStorage)\.setItem\s*\([^,]+,\s*[^)]*(?:senha|password)[^)]*\)`
    - `(?:localStorage|sessionStorage)\[[^\]]+\]\s*=\s*[^;]*(?:senha|password)`
    - Objetos serializados contendo chaves `"senha":` ou `"password":` passados para `JSON.stringify` e gravados no storage.
  - Prova de controle negativo: testar função contra snippets de código vulneráveis (ex: o trecho do código legado da v1) confirmando que o alarme dispara.
  - Prova de controle positivo: testar contra o diretório real `frontend/` confirmando 0 violações.

### Fase 3: Validação da Suíte Completa
- Executar `python -m pytest tests/test_ticket_13_seguranca_storage_senha_claro.py -v`.
- Executar suite completa `python -m pytest -q`.
- Executar `python reset_ambiente.py`.

### Fase 4: Entrega & Governança
- Commit com `closes #54`.
- Push para `origin/main`.
- Fechar Issue #54 no GitHub.

