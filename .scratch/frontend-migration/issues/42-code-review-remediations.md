# Issue TASK-042: Remediações do Code Review (FastAPI Dist Mount, React API & Offline Queue, Hash Portaria 671 e Constituição)

**Title:** TASK-042: Remediações do Code Review (FastAPI Dist Mount, React API & Offline Queue, Hash Portaria 671 e Constituição)  
**Status:** `closed`  
**Data:** 2026-11-05  
**Autor:** Victor Lacerda / Equipe de Arquitetura Kairós  
**Labels:** `ready-for-agent`, `bugfix`, `compliance`, `frontend`

---

## Descrição da Demanda
Atendimento às 4 vulnerabilidades e inconsistências prioritárias apontadas pelo Code Review de dois eixos (Standards e Spec):

1. **Frontend Build & FastAPI Mount:**
   - Correção do `backend/main.py` para priorizar a montagem estática de `frontend/dist` (produção compilada via Vite) com fallback limpo.
   - Adição de `pyjwt>=2.8.0` em `requirements.txt`.
   - Adição de fallback gracioso de conexão em `backend/database.py` quando PostgreSQL não está ativo localmente.

2. **React API Integration & Fila Offline:**
   - Implementação de `frontend/src/core/store/offline-queue-store.ts` via Zustand com persistência em localStorage e sincronização com `/api/ponto/sincronizar-offline`.
   - Criação do cliente de API `frontend/src/core/api/client.ts`.
   - Integração da página `PunchClockPage.tsx` para registro real em `/api/ponto/registrar` e geração de recibos provisórios offline (FR-008 e FR-009).

3. **Conformidade Regulatória Portaria 671 (Anexo V):**
   - Implementação de `calcular_hash_anexo_v_oficial` em `backend/portaria671.py` separando o hash legal estrito de 73 posições da auditoria fiscal do encadeamento interno do razão.

4. **Alinhamento Constitucional:**
   - Atualização de `docs/CONSTITUICAO.md` e `.specify/memory/constitution.md` formalizando a transição para Vite + React 19 + TypeScript + Tailwind CSS.

## Validação
- `npm run build` compilado com 0 erros TypeScript.
- Suíte completa de 64 testes automatizados do `pytest` executada com sucesso.
- Ambiente resetado para estado de fábrica `PRISTINE` via `python reset_ambiente.py`.

