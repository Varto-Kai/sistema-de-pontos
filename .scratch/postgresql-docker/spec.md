# Spec: PostgreSQL 16 com Docker Compose e Fail-Fast

- **Design Document:** `docs/designs/postgresql-docker-infraestrutura.md`
- **Issue:** #62
- **Status:** Approved / In Progress
- **Summary:** Provisionamento de PostgreSQL 16 Alpine via Docker Compose, parametrização centralizada via `.env`, remoção do fallback silencioso de SQLite (fail-fast), garantia transacional de NSR via lock consultivo transacional nativo (`pg_advisory_xact_lock(1001)`), isolamento do ciclo de vida no lifespan do FastAPI (`pg_advisory_xact_lock(19842026)`), suíte de testes unitários isolada em memória (`sqlite:///:memory:`) e testes de integração contratuais contra o PostgreSQL.
