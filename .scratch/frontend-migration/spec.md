# Spec: Migração da Arquitetura de Frontend para Vite + React 19 + TypeScript + Tailwind CSS

**Status:** `ready-for-agent`  
**Data:** 2026-11-05  
**Contexto:** Kairós - Sistema de Registro, Gestão de Ponto e PTRP (Portaria MTP 671/2021 & LGPD)  
**Referência Arquitetural:** `docs/adr/ADR-001-stack-tecnologica.md` (Revisado) e `AGENTS.md`

---

## Problem Statement

Atualmente, o frontend do Kairós é mantido em Vanilla JavaScript (`frontend/app.js` com ~83 kB) e um arquivo HTML monolítico (`frontend/index.html` com ~110 kB). À medida que o sistema incorporou regras corporativas e fiscais densas — tais como cálculo de jornada CLT em tempo real, auditoria criptográfica com encadeamento de hashes SHA-256 da Portaria 671, fila de contingência com reconciliação offline e governança de competências com perfis RBAC — a interface passou a sofrer com:
1. Dificuldade de manutenção devido ao estado global disperso no DOM e variáveis soltas.
2. Ausência de checagem estática de tipos, gerando riscos de inconsistência nos contratos de API entre backend (FastAPI/Pydantic) e cliente.
3. Impossibilidade de testar componentes visuais de forma unitária ou isolada.
4. Acoplamento excessivo que dificulta a evolução do Design System (anti-"AI slop", temas Dark/Light e acessibilidade WCAG).

---

## Solution

Criar uma nova infraestrutura de frontend modular baseada em **Vite + React 19 + TypeScript + Tailwind CSS**, organizada por arquitetura de domínios/funcionalidades (*Feature-Based Architecture*), integrada ao ecossistema moderno com:
- **TanStack Query (React Query v5)** para cache, revalidação e mutações com a API FastAPI.
- **Zustand** para gerenciamento de estado local previsível (sessão do colaborador/gestor, preferências de tema Claro/Escuro, modal states e fila de batidas offline).
- **React Router v7** com layouts compartilhados e Route Guards tipados para os papéis de Colaborador, Gestor e Administrador.
- **Tailwind CSS + Radix UI Primitives + Lucide Icons** garantindo a identidade visual expressiva de Kairós (Syne, Plus Jakarta Sans, DM Mono, paleta GBSN e cartões `rounded-2xl`).
- Pipeline de build com Hot Module Replacement (HMR) em desenvolvimento via Vite proxy e saída otimizada servida estaticamente pelo FastAPI em produção.

---

## User Stories

1. As a Colaborador, I want a modern, fast, and responsive interface to register my punch (REP-P), so that I receive immediate visual feedback and my digital receipt without page freezes.
2. As a Colaborador, I want to use the system when offline, so that my punches are stored safely in a local queue and automatically synced when the network returns.
3. As a Colaborador, I want to view my monthly timesheet (Espelho de Ponto) with clearly separated original punches and adjustments, so that I can audit and sign my monthly journal.
4. As a Colaborador Plantonista, I want to see and accept the LGPD biometric consent term upon my first login, so that my facial and location telemetry comply with privacy law.
5. As a Gestora de RH, I want an executive team dashboard showing real-time presence indicators, so that I can quickly spot delays, absences, and pending adjustments.
6. As a Gestora de RH, I want to review, approve, or reject punch adjustment requests with medical certificates (with CID secrecy protection), so that timesheet consolidation complies with legal and clinical standards.
7. As an Administrador / Auditor, I want to trigger cryptographic audits of SHA-256 hash chains and download official tax files (AFD and AEJ), so that tax inspections can be answered immediately.
8. As any User, I want an accessible interface compliant with high-contrast rules and seamless Dark/Light mode toggle, so that I can work comfortably in any lighting condition.
9. As a Frontend Engineer, I want strong end-to-end TypeScript types matching backend Pydantic schemas, so that API contract breaking changes are caught at compile time.

---

## Implementation Decisions

### Phase 1: Base Scaffold & Infrastructure
- Inicialização do projeto frontend em `frontend/` utilizando o runtime Node.js v26 LTS instalado no host.
- Configuração do Vite com template React 19 + TypeScript (`vite.config.ts`), definindo alias `@/*` para imports absolutos e configurando proxy reverso para `http://localhost:8000` em ambiente de desenvolvimento.
- Configuração do Tailwind CSS v4 / PostCSS integrado com as fontes tipográficas oficiais (`Syne`, `Plus Jakarta Sans`, `Chivo`, `DM Mono`) e tokens da paleta GBSN (`#FF4800`, `#141CC9`, `#5646CE`, `#46C655`, `#E95095`).
- Configuração do TanStack Query Client provider com retry policies inteligentes para resiliência de rede.
- Configuração da árvore de rotas via React Router v7 com shell de layout (`AppLayout`, `Header`, `Sidebar`, `ThemeToggle`).
- Armazenamento modular por pastas:
  - `src/core/` (API client, HTTP interceptors, types compartilhados, hooks de tema).
  - `src/components/ui/` (botões, cards `rounded-2xl`, badges fiscais, inputs, modais e anéis Donut SVG).
  - `src/features/auth/` (Login, seleção rápida de perfis de teste e gerenciamento de token JWT).
  - `src/features/ponto/` (Registro REP-P, comprovante fiscal, telemetria de NSR e fila offline).
  - `src/features/ptrp/` (Painel do gestor, aprovação/recusa de ajustes e atestados).
  - `src/features/espelho/` (Visualização mensal, cálculo de saldo e assinatura eletrônica).
  - `src/features/admin/` (Auditoria criptográfica, fechamento de competência, exportação AFD/AEJ e folha).

---

## Testing Decisions

- **Testes de Comportamento Externo:** O scaffold deve fornecer scripts de verificação de tipos (`npm run build` / `tsc --noEmit`) e testes unitários de componentes críticos (ex: renderização de comprovante de ponto, cálculo visual de saldo e alternância de tema).
- **Compatibilidade com Backend:** Os endpoints FastAPI existentes (`/api/auth/*`, `/api/ponto/*`, `/api/ptrp/*`, `/api/fiscal/*`) devem ser consumidos sem exigir alterações estruturais nas rotas já testadas e validadas pela suíte Pytest.
- **Higiene do Ambiente:** Nenhuma alteração no frontend deve corromper o banco `pontos.db`. Sempre manter a rotina de reset de ambiente limpo.

---

## Out of Scope

- Modificação dos motores de cálculo trabalhista do backend (`CalculationEngine`, `Portaria671AFD`).
- Alteração nos contratos de API do FastAPI existentes.
- Descontinuação imediata do backend Python existente (o FastAPI continuará sendo a espinha dorsal de API e serviço de assets).

---

## Further Notes

- A execução do scaffold será delegada ao agente especialista **`frontend-senior-architect`**, garantindo aplicação minuciosa do Design System e das regras do `AGENTS.md`.
