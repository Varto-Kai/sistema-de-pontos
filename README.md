# Kairós — Sistema de Ponto Eletrônico (REP-P) & Gestão de DP

Plataforma corporativa para **registro eletrônico de ponto por programa (REP-P)**, **tratamento e fechamento de jornada (PTRP)** e **rotinas de Departamento Pessoal (DP)** em conformidade com a **Portaria MTP nº 671/2021** e a **LGPD**.

> **Guia de uso sem termos técnicos:** [Manual do Usuário](docs/MANUAL_DE_USO_PLATAFORMA.md)

---

## Desenvolvimento 100% com IA — guiado por método

Este projeto foi desenvolvido **100% com apoio de Inteligência Artificial**, conduzido por processo de engenharia estruturado (sem prompts improvisados):

- **Spec-Driven Development (SDD):** especificações funcionais e documentos de design revisados antes do código (`docs/specs/`, `docs/designs/`).
- **Decisões Arquiteturais (ADRs):** 8 ADRs registrando trade-offs técnicos de stack, segurança, Event Sourcing e banco único (`docs/adr/`).
- **Guardrails de Engenharia e Compliance:** regras invioláveis definidas em `AGENTS.md` (coleta livre da Portaria 671, Event Sourcing no core transacional e design system autoral).
- **Verificação Contínua:** suíte automatizada de testes cobrindo regras CLT, cadeia SHA-256/NSR, segurança e contratos PostgreSQL, além de commits vinculados a Issues do GitHub.

---

## Principais Recursos

- **Coleta REP-P Livre & Inviolável (Portaria 671):** nunca bloqueia marcações por horário ou escala; gera **NSR contínuo**, encadeamento criptográfico **SHA-256** e suporta modo offline assinado.
- **Totem / Quiosque Multi-Filiais (`/totem`):** operação compartilhada por matrícula/CPF + PIN com contingência offline e auditoria visual por filial.
- **Rotinas de PTRP & DP:** cálculo automático de horas, tolerâncias CLT (Art. 58), intrajornada (Art. 71), adicional noturno e hora ficta (Art. 73), banco de horas, espelho com assinatura eletrônica, escalas CLT, férias, atestados com sigilo LGPD, admissão digital e GED.
- **Auditoria Fiscal:** validação da cadeia SHA-256 em tempo real e exportação oficial de **AFD** (Tipos 1, 7 e 9) e **AEJ**.

---

## Arquitetura & Stack

- **Arquitetura:** Monólito Modular com **Clean Architecture** (Ports & Adapters) e **Event Sourcing + CQRS** no Core Transacional (`event_store` imutável + projeções de leitura).
- **Backend:** Python 3.12+, **FastAPI**, **SQLAlchemy Core**, **Alembic**, **PostgreSQL 16**.
- **Frontend:** **React 19**, **TypeScript**, **Vite 6**, **Tailwind CSS v4**, TanStack Query v5, Zustand, React Router v7.
- **Design System:** *Cockpit Editorial — Papel & Selo* (Modo Claro/Escuro nativo) com tipografia `IBM Plex Sans` + `IBM Plex Mono`.

---

## Estrutura do Repositório

```text
├── backend/     # API FastAPI, domínios CLT/Portaria 671, Event Sourcing e repositórios
├── frontend/    # SPA React 19 + TypeScript (organizada por feature)
├── alembic/     # Migrações versionadas do banco PostgreSQL
├── docs/        # Manual, ADRs, arquitetura, especificações (specs/) e glossário
├── scripts/     # Scripts de inicialização Docker/local e utilitários administrativos
└── tests/       # Suíte pytest (regras CLT, segurança, Event Sourcing e integração)
```

---

## Como Executar

### Via Docker Compose (Recomendado)

Sobe **PostgreSQL 16**, **Backend FastAPI** e **Frontend Nginx/React**:

```bash
# Windows
.\scripts\docker-start.bat

# Linux / macOS
./scripts/docker-start.sh
```

Ou manualmente:
```bash
python scripts/ensure_secret_key.py
docker compose up -d --build
```

- **Aplicação Web:** `http://localhost:3000`
- **API / Swagger:** `http://localhost:8000/docs`

### Execução Local (Desenvolvimento)

Requer **Python 3.12+**, **Node.js 20+** e **PostgreSQL 16** configurado em `.env` (use `.env.example` como base):

```bash
# Backend
pip install -r requirements.txt
alembic upgrade head
python run.py

# Frontend (em outro terminal)
cd frontend && npm install && npm run dev
```

- **Frontend Dev:** `http://localhost:5173` | **API:** `http://localhost:8000/docs`

---

## Contas Prontas para Teste

| Perfil | E-mail | Senha | Acesso principal |
| :--- | :--- | :--- | :--- |
| **Colaborador (Comercial)** | `colaborador@kairos.com.br` | `colab123` | Ponto, espelho, assinatura e solicitações |
| **Colaborador (Noturno)** | `carlos@kairos.com.br` | `carlos123` | Termo LGPD e jornada 12x36 noturna |
| **Colaborador (Frota)** | `lucas.silva@vanguardalog.com.br` | `demo123` | Escala 12x36 diurna |
| **Gestora RH / DP** | `gestor@kairos.com.br` | `gestor123` | Dashboard, PTRP, escalas, férias, GED e totens |
| **Administrador / Auditor** | `admin@kairos.com.br` | `admin123` | Acesso total, auditoria SHA-256 e AFD/AEJ |

---

## Testes & Documentação

```bash
pytest                    # Executa a suíte de testes automatizados
python reset_ambiente.py  # Restaura o banco local ao estado inicial limpo
```

- [Manual do Usuário](docs/MANUAL_DE_USO_PLATAFORMA.md) · [Deploy Docker](docs/DEPLOY_DOCKER.md) · [Arquitetura e Regras](docs/ARQUITETURA_REGRAS_NEGOCIO.md)
- [Visão do Produto](docs/PRODUCT.md) · [Glossário](docs/GLOSSARY.md) · [ADRs](docs/adr/)
