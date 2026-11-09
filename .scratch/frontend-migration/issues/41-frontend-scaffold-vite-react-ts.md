# Issue TASK-041: Scaffold e Migração da Arquitetura Frontend (Vite + React 19 + TypeScript + Tailwind CSS)

**Title:** TASK-041: Scaffold e Migração da Arquitetura Frontend (Vite + React 19 + TypeScript + Tailwind CSS)  
**Status:** `closed`  
**Data:** 2026-11-05  
**Autor:** Victor Lacerda / Equipe de Arquitetura Kairós  
**Labels:** `ready-for-agent`, `frontend`, `architecture`

---

## Descrição da Demanda
Revisão e modernização da arquitetura do frontend do Kairós conforme deliberado em `/grill-with-docs` e formalizado na revisão da `ADR-001-stack-tecnologica.md` e `.scratch/frontend-migration/spec.md`.

## Entregas Realizadas
1. **Revisão da ADR-001:** Formalização da stack Vite + React 19 + TypeScript + Tailwind CSS v4 + TanStack Query v5 + Zustand + React Router v7.
2. **Scaffold Modular Base:**
   - Criação da árvore `frontend/src/` com isolamento por features (`features/{ponto, ptrp, espelho, admin}`).
   - Tooling configurado (`package.json`, `vite.config.ts`, `tsconfig.json`, `tsconfig.app.json`, `tsconfig.node.json`).
   - Implementação de Design System com suporte a Dark/Light Mode e fontes oficiais (`Syne`, `Plus Jakarta Sans`, `Chivo`, `DM Mono`).
   - Componentes utilitários de UI (`Button`, `Card` rounded-2xl, `Badge`, `ThemeToggle`) e layouts estruturados (`AppLayout`, `Header`).
3. **Backup dos Arquivos Legados:** Preservados em `frontend/legacy/`.
4. **Verificação de Compilação:** `npm run build` executado com sucesso gerando bundle otimizado em `frontend/dist/`.
5. **Higiene:** `pontos.db` resetado para estado de fábrica `PRISTINE` via `reset_ambiente.py`.
