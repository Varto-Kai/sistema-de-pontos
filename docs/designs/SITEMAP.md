# Designs Sitemap

Índice central de documentos de design técnico (RFCs / Design Docs) do Kairós.

| Design | Data | Autor | Componentes Afetados | Descrição |
| :--- | :--- | :--- | :--- | :--- |
| [postgresql-docker-infraestrutura.md](./postgresql-docker-infraestrutura.md) | 2026-11-09 | Victor Lacerda | `backend/database.py`, `backend/main.py`, `docker-compose.yml`, `reset_ambiente.py`, `tests/` | Configuração do PostgreSQL 16 Alpine via Docker Compose, remoção do fallback silencioso (*fail-fast* via `.env`), dimensionamento de pool SQLAlchemy para concorrência de NSR (Portaria 671) e isolamento de SQLite em memória para testes unitários. |
