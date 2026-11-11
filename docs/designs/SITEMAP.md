# Designs Sitemap

Índice central de documentos de design técnico (RFCs / Design Docs) do Kairós.

| Design | Data | Autor | Componentes Afetados | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| [postgresql-docker-infraestrutura.md](./postgresql-docker-infraestrutura.md) | 2026-11-09 | Victor Lacerda | `backend/database.py`, `backend/main.py`, `docker-compose.yml`, `reset_ambiente.py`, `tests/` | Configuração do PostgreSQL 16 Alpine via Docker Compose, remoção do fallback silencioso (*fail-fast* via `.env`), dimensionamento de pool SQLAlchemy para concorrência de NSR (Portaria 671) e isolamento de SQLite em memória para testes unitários. |
| [provisionamento-onboarding-solides-multiadmin.md](./provisionamento-onboarding-solides-multiadmin.md) | 2026-11-10 | Victor Lacerda | `backend/database.py`, `backend/core/`, `backend/domains/`, `backend/routers/`, `backend/adapters/`, `frontend/src/features/`, `tests/` | Sistema de provisionamento por convites com TTL diferenciado, Day-0 via INITIAL_ADMIN_EMAIL com conta nominal de setup e descomissionamento seguro, governança Multi-Admin (mínimo de 2 admins ativos) com lock anti-TOCTOU agnóstico e motor ETL de migração cadastral do Solides Ponto (Portaria MTP 671/2021 & LGPD). |
| [executive-demo-and-guided-tour.md](./executive-demo-and-guided-tour.md) | 2026-11-11 | Varto-Kai | `backend/seeds/`, `backend/routers/demo.py`, `frontend/src/components/demo/`, `frontend/src/layouts/AppLayout.tsx`, `tests/test_demo_environment.py` | Ambiente de demonstração executiva para Diretor de Operações e lideranças com massa fictícia realista ("Vanguarda Logística"), tour guiado universal com spotlights, comprovação visual de integridade backend (132/132 testes OK) e restauração instantânea idempotente. |
