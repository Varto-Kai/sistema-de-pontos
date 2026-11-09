# TASK-062: Configuração e Infraestrutura PostgreSQL 16 com Docker Compose e Fail-Fast

- **Type:** task
- **Status:** resolved
- **Issue:** https://github.com/Varto-Kai/sistema-de-pontos/issues/62
- **Design:** `docs/designs/postgresql-docker-infraestrutura.md`

## Description
Implementar a infraestrutura de banco de dados PostgreSQL 16 via Docker Compose com fail-fast, eliminação de fallback silencioso para SQLite em runtime, serialização atômica de NSR com lock consultivo transacional nativo (Portaria 671), ciclo de vida lifespan com proteção multi-worker e isolamento de testes unitários em memória.

## Checklist de Arquivos
- [x] `docker-compose.yml` (Criado com postgres:16-alpine, shm_size 256mb, TZ America/Sao_Paulo, healthcheck pg_isready)
- [x] `.env.example` (Criado com variáveis de banco de dados e pool QueuePool)
- [x] `requirements.txt` (Modificado: adicionado python-dotenv>=1.0.1)
- [x] `backend/database.py` (Modificado: Fail-Fast, QueuePool 5/10, montagem dinâmica de DATABASE_URL, engine.raw_connection, tradução BEGIN IMMEDIATE -> pg_advisory_xact_lock(1001), thread safety SQLite em testes)
- [x] `backend/core/ports.py` (Modificado: declaração de desfazer_transacao em RepPRepositoryPort)
- [x] `backend/repositories/sql_repositories.py` (Modificado: desfazer_transacao, fechar e suporte a injeção de conn)
- [x] `backend/domains/rep_p.py` (Modificado: bloco estruturado try / except: repo.desfazer_transacao() / finally: repo.fechar() no _gravar_ponto_core)
- [x] `backend/main.py` (Modificado: remoção de init_db global, lifespan assíncrono com tolerância de 5s, fail-fast e lock consultivo distribuído pg_advisory_xact_lock(19842026), < 100 linhas)
- [x] `reset_ambiente.py` (Modificado: load_dotenv e saneamento para PostgreSQL 16)
- [x] `tests/conftest.py` (Criado: sqlite:///:memory: padrão para isolamento de testes, session fixture com init_db e reset_ambiente)
- [x] `tests/integration/test_postgres_contracts.py` (Criado: testes contratuais de tradução SQL e concorrência de 20 batidas simultâneas com 4 workers contra PostgreSQL 16 com serialização estrita de NSR)
- [x] `docs/adr/ADR-005-postgresql-docker-infraestrutura.md` (Criado e aceito)

## Answer
Implementação concluída com 100% de conformidade com o design técnico `docs/designs/postgresql-docker-infraestrutura.md`. Todos os 108 testes unitários e de integração passam com sucesso (5.37s). Container `kairos-postgres-16` em execução e saudável. Estado pristine restaurado no banco de dados.
