# Configuração e Infraestrutura PostgreSQL 16 com Docker Compose

* **Author:** Victor Lacerda
* **Date:** 2026-11-09

## Overview

Este documento estabelece o plano conceitual para a transição definitiva da camada de persistência do Kairós para **PostgreSQL 16 corporativo via Docker Compose**. 

O Kairós opera como um Registrador Eletrônico de Ponto por Programa (REP-P) e Programa de Tratamento de Registro de Ponto (PTRP) sob conformidade com a Portaria MTP nº 671/2021 e CLT. O sistema atual possui um fallback silencioso em `backend/database.py` que reverte qualquer falha de conexão do PostgreSQL para um banco de arquivo local `sqlite:///pontos.db`. Essa abordagem introduz riscos de integridade fiscal e contábil: divergência de bases, quebra de encadeamento criptográfico SHA-256 e inconsistências na sequência do Número Sequencial de Registro (NSR).

A proposta elimina o fallback silencioso em favor de *fail-fast* estrito, introduz orquestração via Docker Compose com verificação de saúde (*healthcheck*), dimensiona o pool de conexões para concorrência de batidas com lock de tabela (`LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE`), centraliza o ciclo de vida da conexão no hook assíncrono `lifespan` do FastAPI e isola o SQLite exclusivamente para execuções da suíte de testes unitários rápidos.

---

## Analysis

### 1. UX e Ergonomia do Desenvolvedor
A infraestrutura local deve ser provisionada com zero atrito através de um único comando: `docker compose up -d`. Um template `.env.example` versionado e documentado permitirá que novos membros do time configurem o ambiente em menos de 2 minutos. Quando o PostgreSQL estiver inacessível, o backend emitirá logs estruturados e didáticos com o diagnóstico exato e o comando para subir o container, evitando tracebacks opacos do driver DB-API.

### 2. Análise Técnica e Concorrência de NSR (Portaria 671/2021)
O Art. 74 e 80 da Portaria MTP nº 671/2021 exigem que todo registro de ponto receba um NSR estritamente crescente, contínuo e sem lacunas. A implementação no repositório (`SqlRepPRepository.iniciar_transacao_nsr`) utiliza `LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE`. 
Para evitar esgotamento de conexões ou contenção excessiva sob picos de batidas concorrentes:
- O pool do SQLAlchemy será configurado com `QueuePool(pool_size=10, max_overflow=20, pool_timeout=30, pool_recycle=1800, pool_pre_ping=True)`.
- Resolução Inventiva (TRIZ - Princípio 10: Ação Prévia): todos os cálculos pesados (validação de biometria, distância geográfica Haversine e computação de hash SHA-256) devem ser executados *fora* do bloco transacional. O lock de tabela deve ser retido exclusivamente pelo intervalo milimétrico entre `SELECT MAX(nsr)` e `INSERT marcacoes` (< 2 ms).

### 3. Ciclo de Vida da Aplicação e Gestão de Recursos
Atualmente, o DDL e o seed inicial são executados no escopo de importação de `database.py`. Essa prática gera conexões não gerenciadas durante imports estáticos e testes. O startup de `init_db()` e a liberação graciosa do pool (`engine.dispose()`) devem ser migrados para o gerenciador assíncrono `@asynccontextmanager async def lifespan(app: FastAPI)` em `backend/main.py`.

### 4. Isolamento e Ergonomia de Testes Unitários
Para preservar a agilidade do ciclo TDD (execução de testes em menos de 0.5s) e permitir que pipelines ou desenvolvedores rodem testes sem dependência mandatória do daemon Docker, o SQLite será mantido exclusivamente em memória (`sqlite:///:memory:`) configurado programaticamente em `tests/conftest.py`.

---

## Goals vs. Non-Goals

### In-Scope Goals
* **Provisionamento Declarativo:** Criar `docker-compose.yml` na raiz com PostgreSQL 16 Alpine, volume nomeado persistente (`kairos_pgdata`), mapeamento `5432:5432` e healthcheck nativo com `pg_isready`.
* **Configuração Centralizada:** Criar `.env.example` e suporte a `.env` com parâmetros explícitos (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT`, `DATABASE_URL`, `DB_POOL_*`).
* **Fail-Fast no Startup:** Remover fallback silencioso em `backend/database.py`. Abortar inicialização da API com erro explícito se o PostgreSQL não responder.
* **Pool Otimizado:** Implementar `QueuePool(10, 20)` com `pool_pre_ping=True` para suportar até 30 conexões simultâneas e reciclagem a cada 30 minutos.
* **Orquestração Lifespan:** Integrar `init_db()` e `engine.dispose()` no `lifespan` do FastAPI.
* **Sincronização de Utilitários:** Atualizar `reset_ambiente.py` para carregar as variáveis do `.env` e manter os scripts de limpeza em conformidade.
* **Isolamento de Testes:** Garantir que o `pytest` utilize SQLite em memória por padrão via fixtures de teste.

### Out-of-Scope Non-Goals
* **Ferramenta de Migração Declarativa (Alembic):** Não será introduzida nesta etapa, dado que o banco subirá zerado e não há massa de dados pré-existente a migrar.
* **Provisionamento de Cloud Gerenciada:** Serviços gerenciados (ex.: Supabase, Neon, AWS RDS) não fazem parte do escopo local inicial.
* **Reescrita Completa de ORM:** Manter a camada existente `SQLAlchemyCompatCursor` e `SQLAlchemyCompatConnection` sem quebrar compatibilidade com os repositórios em `backend/repositories/`.

---

## Alternatives Weighed

* **Manter o fallback silencioso para SQLite em caso de erro:** Rejeitado. Mascara quedas do banco corporativo e causa divisão de histórico fiscal, violando as regras da Portaria MTP nº 671/2021.
* **Adotar Alembic imediatamente para migrações:** Rejeitado pelo autor durante a ideação. Não há dados legados a migrar e as tabelas são provisionadas com segurança pelo `init_db()` idempotente.
* **Exigir container Docker ativo para toda execução de testes unitários:** Rejeitado. Reduz a produtividade local ao adicionar latência na suíte de testes e criar dependência do daemon Docker para validações rápidas de regras CLT.

---

## Key Decisions & Staging for Next Steps

* **Decisão 1:** Imagem base `postgres:16-alpine` com volume gerenciado `kairos_pgdata`.
* **Decisão 2:** Fail-fast incondicional na inicialização do backend com mensagens de erro amigáveis ao operador.
* **Decisão 3:** Pool SQLAlchemy dimensionado com 10 conexões base + 20 overflow e pre-ping ativo.
* **Decisão 4:** `init_db()` e `engine.dispose()` migrados para o evento `lifespan` do FastAPI.
* **Decisão 5:** SQLite restrito à fixture em memória (`:memory:`) da suíte `pytest`.

**Próximos Passos:** 
Aprovação do Brief de Conceito para avanço ao desenho técnico detalhado (`/egm-draft`) e subsequente implementação com abertura de issue no repositório.
