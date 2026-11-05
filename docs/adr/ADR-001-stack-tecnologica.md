# ADR 001: Definição da Stack Tecnológica e Critérios de Eficiência

**Status:** REVISADO / APROVADO  
**Data Original:** 2026-11-03  
**Data da Revisão:** 2026-11-05  
**Decisores:** Time de Engenharia de Software, Frontend Senior Architect & Backend Senior Architect  
**Contexto do Projeto:** Kairós - Sistema de Registro, Gestão de Ponto e PTRP (Portaria MTP 671/2021 & LGPD)

---

## 1. Contexto e Problema de Engenharia

O Kairós é um sistema corporativo de coleta de marcações de jornada (REP-P), apuração trabalhista (PTRP), governança de competências mensais e conformidade fiscal sob a Portaria MTP nº 671/2021 e CLT.

Com o amadurecimento das funcionalidades (auditoria criptográfica SHA-256 em tempo real, fila de sincronização offline com detecção de adulteração de relógio, apuração complexa de espelho de ponto e aprovação de ajustes de jornada com múltiplos perfis RBAC), a interface web cresceu significativamente em complexidade de estado, exigindo:
1. **Componentização Reativa e Previsível:** Isolamento dos fluxos de registro REP-P, apuração PTRP e relatórios fiscais em componentes autocontidos com tipagem estática ponta a ponta.
2. **Sincronização de Estado Robusta:** Cache e sincronização assíncrona desacoplados da renderização para lidar com chamadas frequentes de telemetria, telemetria de NSR e modo offline.
3. **Acessibilidade e Design System Rígido:** Manter a identidade visual anti-"AI slop" descrita em `AGENTS.md` (Syne, Plus Jakarta Sans, DM Mono, paleta GBSN e cartões `rounded-2xl`) com controle total de tokens de estilo e suporte impecável a Dark/Light Mode.

---

## 2. Decisão Técnica da Stack

### A. Backend & Runtime: Python 3.12+ com FastAPI
- **Manipulação Criptográfica e Numérica Nativa:** Cálculos de hashes SHA-256 encadeados, telemetria NTP e manipulação temporal determinística (`datetime`, `timedelta`).
- **Validação e Contratos Estritos via Pydantic v2:** Modelagem de entrada/saída com validação rigorosa de payloads da API.
- **Clean Architecture Concêntrica & ASGI (Uvicorn):** Inversão de dependência (DIP) com Ports estruturais via `typing.Protocol` (conforme `ADR-003`).

### B. Persistência & Banco de Dados: PostgreSQL 18 (com Camada de Abstração SQLAlchemy / SQLite Local)
- **Garantia Transacional ACID Estrita:** Lock pessimista na geração do NSR sequencial contínuo sem lacunas (Portaria 671).
- **Camada ORM/Core com SQLAlchemy 2.0:** Suporte unificado a PostgreSQL em produção e SQLite local/em memória para testes unitários de execução em milissegundos.

### C. Frontend: Vite + React 19 + TypeScript + Tailwind CSS
- **React 19 & TypeScript:** Tipagem estática rigorosa para todos os contratos da API, modelos de dados de NSR, marcações e cálculo de ponto, eliminando bugs de runtime em telas com estados complexos.
- **Vite:** Build tool moderno com Hot Module Replacement (HMR) instantâneo em desenvolvimento e geração de bundles ultra-otimizados com tree-shaking para produção.
- **Tailwind CSS + Headless UI / Radix Primitives + Lucide Icons:** Garante fidelidade absoluta à identidade Kairós (paleta GBSN, cartões `rounded-2xl`, anéis Donut SVG, tipografia expressiva) com acessibilidade WCAG nativa sem dependência de bibliotecas de componentes monolíticas/engessadas.
- **TanStack Query (React Query v5):** Camada dedicada de cache, revalidação e mutação para os endpoints REST do FastAPI.
- **Zustand:** Gerenciamento do estado cliente local (sessão/auth, preferências de tema Claro/Escuro, filtros de tela e orquestração da fila de sincronização offline).
- **React Router v7:** Roteamento SPA declarativo com layouts compartilhados e Route Guards tipados por perfil (Colaborador, Gestor, Administrador).

---

## 3. Topologia de Repositório e Deploy

Adota-se a topologia de **Monólito Modular**:
- O código-fonte do frontend reside em `frontend/` dentro do próprio repositório.
- **Em Desenvolvimento:** Vite executa em servidor dedicado (`http://localhost:5173`) com proxy reverso configurado para a API FastAPI (`http://localhost:8000`).
- **Em Produção:** O comando de build do Vite gera artefatos estáticos otimizados em `frontend/dist`, servidos diretamente pelo FastAPI ou por um gateway/reverse proxy (Nginx/Caddy).

---

## 4. Consequências e Trade-offs

- **Positivas:**
  - Código do frontend desacoplado em arquitetura modular baseada em features (`features/auth`, `features/ponto`, `features/ptrp`, `features/espelho`, `features/admin`).
  - Segurança de tipos ponta a ponta com TypeScript alinhado aos modelos Pydantic do backend.
  - Eliminação de bugs de re-renderização e controle fluido da fila de batidas offline e sincronização em lote.
  - Testabilidade completa de componentes e hooks de forma isolada.
- **Negativas / Mitigações:**
  - Introdução de Node.js e pipeline de build no ciclo do frontend.
  - **Mitigação:** Utilização do Node.js v26 LTS já disponível no ambiente (`C:\Program Files\nodejs\node.exe`), scripts npm padronizados no `package.json` e possibilidade de build multi-stage em Docker sem dependências de Node.js na imagem final do Python.
