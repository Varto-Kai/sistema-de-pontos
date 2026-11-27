# ADR 008: PostgreSQL Único, Migrações Versionadas com Alembic e SQLAlchemy Core Nativo

**Status:** accepted  
**Data:** 2026-11-27  
**Issue:** #168  
**Substitui parcialmente:** `ADR-005` (itens 5, 6 e 7 quanto a `_translate_sql`, `init_db()` com DDL no `lifespan` e uso de SQLite em memória nos testes)

---

## Contexto & Problema

Após a adoção do PostgreSQL na `ADR-005`, a camada de persistência (`backend/database.py`) manteve suporte dual a SQLite exclusivamente para a suíte de testes unitários e de integração, apoiada em três mecanismos frágeis:

1. **Tradutor de SQL por Regex (`_translate_sql`):** Substituir todo `?` por `%s` quebrava consultas que continham `?` dentro de literais de texto (ex.: justificativas ou observações de colaboradores). Injetar `RETURNING id` por expressão regular falhava em tabelas sem coluna `id` (ex.: `configuracoes_sistema`, `aggregate_snapshots`, `projection_watermarks`) e exigia listas de exceção manuais.
2. **DDL Ad-Hoc no Arranque (`init_db()`):** Criação e alteração de tabelas (`ALTER TABLE`) executadas no startup da aplicação com blocos `try / except Exception: pass`, mascarando falhas reais de migração e sem histórico versionado nem caminho de reversão (`downgrade`).
3. **Divergência entre Testes e Produção:** A suíte de testes rodava em `sqlite:///:memory:` com `StaticPool` e travas em memória (`threading.RLock`), ocultando diferenças reais de dialeto, tipos (`JSONB`, `TIMESTAMP`, `SERIAL`), locks consultivos e ordenação do PostgreSQL.

---

## Decisão Arquitetural

1. **PostgreSQL Único (Fim do SQLite):**
   - Remoção completa de `sqlite3`, do arquivo residual `pontos.db`, de `IS_POSTGRES`, de `BEGIN IMMEDIATE`, de `INSERT OR IGNORE` e das travas em memória.
   - O sistema passa a operar exclusivamente sobre PostgreSQL em todos os ambientes (`development`, `test` e `production`).
   - **Isolamento Automático de Testes (`kairos_ponto_test`):** A suíte `pytest` (`tests/conftest.py`) conecta automaticamente a um banco dedicado cujo nome termina obrigatoriamente em `_test` (padrão `kairos_ponto_test`), criando-o sob demanda via conexão ao banco administrativo `postgres` em modo `AUTOCOMMIT` quando ausente, e tolerando ambientes (como CI) em que o banco `_test` já venha pré-criado sem permissão `CREATEDB`. Uma trava explícita impede limpeza automática (`TRUNCATE`) caso o banco configurado não termine em `_test`.

2. **Migrações Versionadas com Alembic e Padrão Fail-Safe:**
   - Toda alteração de schema passa a ser versionada em `alembic/versions/` a partir da revisão inicial `0001_schema_inicial` (34 tabelas, constraints e índices em DDL nativo PostgreSQL).
   - **Produção (Docker):** O script `entrypoint.sh` executa `alembic upgrade head` com `set -eu` (fail-fast) uma única vez antes de iniciar os workers Uvicorn.
   - **Desenvolvimento e Testes (`AUTO_MIGRATE`):** O comportamento automático no `lifespan` é controlado pela variável `AUTO_MIGRATE`, com padrão estrito **`false`**. Mesmo se `AUTO_MIGRATE=true` estiver definido acidentalmente, o sistema bloqueia a auto-migração quando `ENVIRONMENT=production`.
   - **Estratégia de Baseline:** Bancos preexistentes criados pelo antigo `init_db()` recebem carimbo inicial via `alembic stamp 0001_schema_inicial` antes do primeiro deploy com Alembic, evitando erros de tabelas já existentes.

3. **SQLAlchemy Core Nativo (Sem Adaptador Falso e Sem ORM):**
   - Remoção definitiva de `SQLAlchemyCompatConnection`, `SQLAlchemyCompatCursor`, `DictRow` e `_translate_sql`. `get_connection()` retorna diretamente `engine.connect()` (`sqlalchemy.engine.Connection`).
   - Todas as consultas utilizam `sqlalchemy.text()` com parâmetros nomeados (`:param`), `RETURNING id` explícito com `.scalar_one()` quando o ID gerado é necessário, e `ON CONFLICT ... DO NOTHING / DO UPDATE` nativos do PostgreSQL.
   - Cláusulas `IN (...)` dinâmicas utilizam `bindparam(..., expanding=True)` com guarda explícita para listas vazias, eliminando interpolação manual de placeholders.
   - **Fronteira de Leitura (`RowMapping` -> `dict`):** Leituras usam `.mappings().first()` / `.mappings().all()` e convertem imediatamente para `dict(row)` na fronteira do repositório, evitando vazamento de `RowMapping` (somente leitura) para camadas que mutam chaves ou serializam com `json.dumps()`.

4. **Separação entre Schema, Dados Obrigatórios de Produção e Massa Fictícia:**
   - **Schema:** Exclusivo do Alembic.
   - **Produção Limpa:** `seed_dados_obrigatorios_empresa` (pastas canônicas do GED, templates padrão de RH e rubricas padrão de folha por empresa) e provisionamento explícito do primeiro administrador via `provisionar_admin_day_zero` (`INITIAL_ADMIN_EMAIL`) ou CLI de bootstrap em `backend/seeds/seed_base.py`.
   - **Desenvolvimento e Testes:** `seed_dados_dev_test` (empresa fictícia, 4 colaboradores e 5 usuários padrão) restrito a `ENVIRONMENT in ("development", "test")` e executado explicitamente por `reset_ambiente.py`.

5. **Paridade de Versões PostgreSQL (Local vs. Docker/Produção):**
   - O ambiente local de desenvolvimento pode operar em versões mais recentes (ex.: **PostgreSQL 19.0**), enquanto o ambiente conteinerizado de produção e `docker-compose.yml` utilizam **PostgreSQL 16 (`postgres:16-alpine`)**.
   - **Regra de Compatibilidade:** Todas as migrações Alembic e consultas SQL devem utilizar exclusivamente recursos e sintaxe SQL padrão compatíveis com **PostgreSQL 16+**, evitando sintaxes exclusivas de versões posteriores (17/18/19).
   - **Validação Obrigatória Pré-Release:** O teste de conformidade (`tests/test_ticket_09_adr_and_spec_compliance.py`) valida `PostgreSQL >= 16`, e releases destinados à produção devem ser validados com a suíte `pytest` executada contra o container `postgres:16-alpine` em ambiente com Docker/CI disponível.

---

## Consequências & Trade-offs

- **Positivas:**
  - Elimina uma classe inteira de bugs silenciosos (`?` em strings, `RETURNING id` indevido, `except Exception: pass` em migrações e divergências SQLite/PostgreSQL).
  - Histórico auditável e reversível de evolução do schema em produção.
  - Redução significativa de código de infraestrutura em `backend/database.py` e `backend/repositories/unit_of_work.py`.
- **Negativas / Mitigações:**
  - A execução da suíte `pytest` passa a exigir uma instância PostgreSQL acessível localmente ou via CI. **Mitigação:** Criação automática do banco `kairos_ponto_test` em `tests/conftest.py` (com suporte a banco pré-criado em CI) e isolamento total em relação ao banco `kairos_ponto` de desenvolvimento.
