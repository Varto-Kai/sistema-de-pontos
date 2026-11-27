# ADR 005: Infraestrutura de Banco de Dados PostgreSQL 16 via Docker Compose, Fail-Fast e Serialização Atômica de NSR

**Status:** partially superseded by [ADR-008](ADR-008-postgresql-unico-alembic-sqlalchemy-core.md)  
**Data:** 2026-11-09 (atualizada em 2026-11-27 pela ADR-008)  
**Issue:** #62

> **Nota (ADR-008):** A partir de 2026-11-27, o tradutor `_translate_sql`, o `init_db()` com DDL no `lifespan` e o uso de SQLite em memória nos testes (itens 5, 6 e 7 abaixo) foram substituídos por **PostgreSQL único (incluindo `kairos_ponto_test`), migrações versionadas com Alembic e SQLAlchemy Core nativo**. Consulte a `ADR-008`.

---

## Contexto & Problema

O Kairós opera como um Registrador Eletrônico de Ponto por Programa (REP-P) e Programa de Tratamento de Registro de Ponto (PTRP) sob conformidade com a CLT e a Portaria MTP nº 671/2021. O sistema exige garantias transacionais estritas (ACID), integridade de encadeamento criptográfico SHA-256 e geração contínua e ininterrupta do Número Sequencial de Registro (NSR).

Na arquitetura herdada, a camada de banco de dados (`backend/database.py`) continha credenciais fixas e realizava um fallback silencioso via `try/except` para um banco de arquivo local `sqlite:///pontos.db` quando a conexão com o PostgreSQL falhava. Em um sistema fiscal, esse comportamento introduz riscos inaceitáveis:
1. **Split-Brain Ledger:** Falhas temporárias de rede dispersam registros fiscais entre arquivos SQLite locais na máquina do operador e o banco corporativo centralizado, quebrando a auditoria contábil.
2. **Lacunas na Numeração de NSR:** A alternância não gerenciada de dialetos rompe a sequência estrita de NSR e o encadeamento de hashes SHA-256 do AFD (Arquivo Fonte de Dados).
3. **Ausência de Descritor de Infraestrutura Padronizado:** Não havia um descritor declarativo para subida automatizada da instância do PostgreSQL localmente.
4. **Execução de DDL no Import Time:** A chamada `init_db()` era executada no escopo global do módulo `backend/main.py`, gerando condições de corrida entre múltiplos workers Uvicorn.

---

## Decisão Arquitetural

Adotamos a padronização oficial da camada de persistência com as seguintes diretrizes:

1. **Provisionamento Declarativo via Docker Compose:**
   - Serviço `db` baseado na imagem oficial `postgres:16-alpine`.
   - Volume nomeado persistente `kairos_pgdata`.
   - Parâmetros calibrados: `shm_size: 256mb`, `TZ: America/Sao_Paulo`, `max_connections=200`, `shared_buffers=256MB` e verificação de saúde nativa via `pg_isready`.

2. **Princípio Fail-Fast no Startup:**
   - Remoção de qualquer fallback silencioso para SQLite em ambiente de execução de runtime.
   - Janela de tolerância no startup: durante o evento `lifespan`, a aplicação tenta conectar até 5 vezes (intervalo de 1s) para absorver o tempo de boot do container. Se a conexão não se estabelecer, a aplicação aborta com código de erro não-zero e instrui a execução de `docker compose up -d`.

3. **Parametrização Centralizada via Ambiente:**
   - Leitura de variáveis através de `python-dotenv`.
   - Template documentado `.env.example` e resolução dinâmica de `DATABASE_URL` a partir dos componentes `POSTGRES_*`.

4. **Pool Calibrado e Proteção contra Deadlocks:**
   - Configuração de `QueuePool(pool_size=5, max_overflow=10, pool_timeout=30, pool_recycle=1800, pool_pre_ping=True)`.
   - Configuração de timeouts na camada DB-API (`lock_timeout=3000ms`, `statement_timeout=5000ms`) evitando contenção indefinida.

5. **Serialização Atômica de NSR via Lock Consultivo Transacional Nativo:**
   - Substituição de `LOCK TABLE` exclusivo por lock consultivo transacional nativo do PostgreSQL: `SELECT pg_advisory_xact_lock(1001);`, traduzido automaticamente pela camada `SQLAlchemyCompatCursor._translate_sql` a partir do comando `BEGIN IMMEDIATE`.
   - Essa abordagem preserva o encadeamento SHA-256 do último registro gravado sem conflitar com locks de tabela e mantendo total compatibilidade com SQLite em testes.
   - Encapsulamento de persistência no caso de uso com bloco `try / except: repo.desfazer_transacao() / finally: repo.fechar()`, garantindo que conexões e locks sejam imediatamente devolvidos ao pool.

6. **Ciclo de Vida FastAPI com Proteção Multi-Worker:**
   - Migração da invocação de `init_db()` do escopo global do módulo para o hook `lifespan`.
   - Proteção distribuída de DDL e seeds com `SELECT pg_advisory_xact_lock(19842026);`, serializando a inicialização entre múltiplos workers Uvicorn.
   - Descarte formal de conexões via `engine.dispose()` no shutdown.

7. **Isolamento Hermético de Testes Unitários:**
   - Configuração centralizada em `tests/conftest.py` injetando `DATABASE_URL=sqlite:///:memory:` e `StaticPool` por padrão caso nenhuma URL externa seja informada.
   - Suíte de integração dedicada (`tests/integration/test_postgres_contracts.py`) para validar contratos de tradução SQL e concorrência real contra o container PostgreSQL.

---

## Consequências & Mitigações

- **Conformidade Fiscal Absoluta:** Impossibilidade de split-brain ou corrupção de sequência de NSR por alternância acidental de dialeto.
- **Velocidade de Feedback para o Desenvolvedor:** A suíte de mais de 100 testes unitários executa em menos de 10 segundos em memória sem depender de containers ligados.
- **Onboarding Zero-Friction:** Desenvolvedores sobem o ambiente completo com `docker compose up -d` e `python run.py`.
- **Prevenção de Locks Órfãos:** Bloqueio consultivo em nível de transação garante liberação automática no commit/rollback mesmo sob falhas abruptas de worker.
