# Configuração e Infraestrutura PostgreSQL 16 com Docker Compose

*   **Author:** Victor Lacerda
*   **Status:** Approved
*   **Date:** 2026-11-09
*   **Reviewers:** egm-design, egm-structural, egm-style, egm-zoom-out, egm-comprehension, egm-inventive-catalyst
*   **Issue:** Varto-Kai/sistema-de-pontos#62

---

## Overview

Este documento estabelece o design técnico para a transição e padronização da camada de persistência do [Kairós](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s) para **PostgreSQL 16 via Docker Compose**.

O Kairós opera como um Registrador Eletrônico de Ponto por Programa (REP-P) e Programa de Tratamento de Registro de Ponto (PTRP) sob conformidade com a Portaria MTP nº 671/2021 e CLT. O sistema exige garantia transacional ACID, integridade do encadeamento criptográfico SHA-256 e geração contínua do Número Sequencial de Registro (NSR).

Esta especificação define:
1. O provisionamento do banco de dados em container Docker Compose com volume persistente, parâmetros de memória compartilhada (`shm_size`), fuso horário oficial e healthcheck nativo;
2. A parametrização de ambiente com `.env`, eliminando o fallback silencioso para SQLite em runtime em favor do princípio *fail-fast* com janela de tolerância de 5 segundos no startup;
3. A serialização atômica de NSR utilizando lock consultivo transacional nativo do PostgreSQL (`SELECT pg_advisory_xact_lock(1001)`) na camada de tradução DB-API (`_translate_sql`), preservando o encadeamento do `hash_anterior` e mantendo compatibilidade total com SQLite em testes;
4. O encapsulamento transacional seguro em casos de uso com bloco `try / except: repo.desfazer_transacao() / finally: repo.fechar()`, prevenindo conexões órfãs ou inativas com locks retidos no pool;
5. A proteção contra condições de corrida na execução de DDL/seeds durante o hook assíncrono `lifespan` do FastAPI sob múltiplos workers Uvicorn;
6. O isolamento de SQLite em memória para a suíte de testes unitários rápidos via [tests/conftest.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/tests/conftest.py), acompanhado de testes de integração contratuais contra o PostgreSQL no pipeline de CI.

---

## The Problem

Atualmente, [backend/database.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/database.py) possui credenciais e URLs fixas no código-fonte (`DEFAULT_PG_URL = "postgresql+psycopg2://postgres:silentenemy@localhost:5432/kairos_ponto"`) e implementa um bloco `try/except` que mascara falhas de conexão com o PostgreSQL: caso a conexão falhe, o sistema silenciosamente faz fallback para um banco de arquivo local `sqlite:///pontos.db`.

Em um sistema fiscal REP-P/PTRP regido pela Portaria 671, essa estratégia introduz vulnerabilidades críticas:
1. **Divergência de Registros Fiscais (Split-Brain Ledger):** Se o banco de dados principal sofrer instabilidade ou estiver desligado, a aplicação passa a gravar marcações em arquivos SQLite locais dispersos na máquina do operador, quebrando a unicidade e a rastreabilidade da auditoria contábil.
2. **Lacunas e Quebra de Integridade Criptográfica de NSR:** A alternância não controlada entre SQLite e PostgreSQL corrompe a sequência contínua de NSR e o encadeamento de hashes SHA-256 do AFD (Arquivo Fonte de Dados), gerando infrações trabalhistas graves.
3. **Ausência de Context Manager Transacional:** Em [backend/domains/rep_p.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/domains/rep_p.py), o fluxo de registro de ponto não possui bloco `try...finally` garantindo `conn.rollback()` e `conn.close()` incondicionais em caso de exceções na persistência, gerando risco de conexões órfãs com locks retidos no pool.
4. **Fricção de Onboarding e Inconsistência de Ambiente:** Não há descritor de infraestrutura (Docker Compose) padronizado no repositório, obrigando desenvolvedores a configurar instâncias locais de banco de maneira manual e discrepante.
5. **Execução de DDL no Import Time:** Na linha 43 de [backend/main.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/main.py), a chamada direta a `init_db()` roda no escopo global do módulo, executando DDL durante a importação pelo Uvicorn sem gestão formal de ciclo de vida e sem proteção contra múltiplos workers.

---

## Goals

*   **G1 - Provisionamento Determinístico via Docker Compose:** Disponibilizar um arquivo [docker-compose.yml](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/docker-compose.yml) padronizado executando `postgres:16-alpine`, com volume persistente nomeado (`kairos_pgdata`), mapeamento da porta `${POSTGRES_PORT:-5432}:5432`, `shm_size: '256mb'`, `TZ: America/Sao_Paulo`, teto de conexões calibrado (`max_connections=200`) e verificação de integridade nativa (*healthcheck* via `pg_isready`).
*   **G2 - Execução Fail-Fast com Amortecimento de Startup:** Eliminar qualquer fallback silencioso para SQLite em runtime da aplicação. A API deve abortar a inicialização com erro acionável se o PostgreSQL configurado não responder após uma janela de tolerância de 5 segundos (5 tentativas com intervalo de 1s para absorver o tempo de boot do container).
*   **G3 - Parametrização Centralizada via Ambiente:** Padronizar a leitura de credenciais e parâmetros de conexão a partir de arquivo `.env` gerenciado por `python-dotenv`, fornecendo um template [.env.example](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/.env.example) documentado e montagem dinâmica de `DATABASE_URL` para prevenir dessincronização de portas locais.
*   **G4 - Pool Calibrado e Serialização Atômica de NSR:** Implementar a serialização atômica de NSR através de lock consultivo transacional (`SELECT pg_advisory_xact_lock(1001)`) na camada de tradução DB-API para PostgreSQL, alocando conexão sob demanda e dimensionando a engine SQLAlchemy com `QueuePool(pool_size=5, max_overflow=10)` por worker Uvicorn.
*   **G5 - Ciclo de Vida Lifespan com Proteção de Concorrência de Workers:** Remover a chamada global de `init_db()` na linha 43 de [backend/main.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/main.py) e migrar a inicialização para o hook assíncrono `lifespan`, protegido por lock consultivo distribuído (`if IS_POSTGRES: SELECT pg_advisory_xact_lock(19842026);`) para evitar condições de corrida entre múltiplos workers Uvicorn, com encerramento de conexões via `engine.dispose()` no shutdown.
*   **G6 - Isolamento de Testes Unitários e Validação Contratual:** Garantir que a suíte `pytest` execute por padrão contra SQLite em memória (`sqlite:///:memory:`) minimizando latência de I/O em desenvolvimento local, acompanhada de testes de integração contratuais contra o PostgreSQL no pipeline de CI para validação da camada de tradução SQL (`_translate_sql`).
*   **G7 - Sincronização de Utilitários de Limpeza com Ramificação por Dialeto:** Atualizar o utilitário [reset_ambiente.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/reset_ambiente.py) para carregar as variáveis do `.env` e manter a limpeza condicional por dialeto: `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` no PostgreSQL e `DELETE FROM` com limpeza de `sqlite_sequence` no SQLite.

---

## Non-Goals

*   **NG1 - Sistema de Migração Declarativa (Alembic):** Não faz parte deste escopo a introdução de frameworks de migração de schema como Alembic. O banco iniciará limpo e a idempotência estrutural continuará gerida pelas instruções DDL de `init_db()`.
*   **NG2 - Provedores de Banco Gerenciado em Nuvem:** Não faz parte deste escopo o provisionamento de infraestrutura em nuvem (ex.: AWS RDS, Supabase, Neon) ou infraestrutura como código (Terraform). O foco é o ambiente conteinerizado local.
*   **NG3 - Refatoração Completa da Camada de Acesso a Dados:** Manter a camada de compatibilidade DB-API (`SQLAlchemyCompatCursor` e `SQLAlchemyCompatConnection`), preservando as consultas parametrizadas existentes em `backend/repositories/`.

---

## Critical User Journeys (CUJs)

### CUJ 1: Onboarding e Inicialização Local do Ambiente
*   **Given**: O desenvolvedor clonou o repositório Kairós em um ambiente com Docker instalado.
*   **When**: O desenvolvedor copia `.env.example` para `.env`, executa `docker compose up -d` e inicia a aplicação FastAPI (`python run.py`).
*   **Then**: O container PostgreSQL 16 é iniciado; o FastAPI aguarda até 5 segundos caso o socket esteja abrindo, conecta ao banco durante o startup do `lifespan`, adquire lock consultivo de bootstrap, cria as tabelas e insere os registros base (empresa e administrador) sem intervenção manual.

### CUJ 2: Detecção Fail-Fast de Indisponibilidade do Banco
*   **Given**: O container Docker do PostgreSQL está desligado ou inacessível na porta configurada.
*   **When**: O operador ou desenvolvedor tenta iniciar o servidor FastAPI (`python run.py`).
*   **Then**: A aplicação tenta conectar durante a janela de amortecimento (5s) e, persistindo a falha, aborta a inicialização imediatamente emitindo um `RuntimeError` com mensagem explicativa e instrução acionável (`docker compose up -d`), sem gerar arquivos `pontos.db` nem executar em modo degradado.

### CUJ 3: Batida de Ponto Concorrente com Atribuição Atômica de NSR
*   **Given**: Múltiplos colaboradores registram marcações de ponto no mesmo segundo via endpoint REP-P.
*   **When**: Cada requisição valida biometria e geolocalização fora do banco, obtém conexão sob demanda e executa a transação atômica protegida por `pg_advisory_xact_lock(1001)`.
*   **Then**: A transação serializa a leitura do último NSR e hash anterior a partir de `marcacoes`, calcula o novo hash SHA-256 encadeado e insere o próximo NSR contínuo, concluindo o `COMMIT` com latência p95 < 10 ms em ambiente de referência, liberando a conexão de volta ao pool e garantindo conformidade com a coleta irrestrita da Portaria 671 sem estourar o limite de conexões.

### CUJ 4: Execução Isolada da Suíte de Testes
*   **Given**: O desenvolvedor ou esteira de CI executa `pytest` sem ter o container Docker do PostgreSQL ativo.
*   **When**: A suíte de testes unitários é disparada.
*   **Then**: O arquivo [tests/conftest.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/tests/conftest.py) configura `DATABASE_URL=sqlite:///:memory:` no top-level do módulo (caso não injetada previamente), `get_connection()` entrega conexões de `StaticPool` compartilhadas, e todos os testes de regras de negócio e cálculo trabalhista CLT executam em memória sem dependência de serviços externos.

---

## Architecture & System Design

### 1. Visão Geral da Arquitetura de Persistência

A infraestrutura adota a topologia onde o PostgreSQL 16 Alpine roda isolado em container gerenciado pelo Docker Compose, com armazenamento persistente em volume nomeado e acessível na porta padrão 5432.

```mermaid
flowchart TD
    subgraph Host ["Máquina Host / Desenvolvedor"]
        ENV[".env / Variáveis de Ambiente"]
        CLI["FastAPI / Uvicorn (Runtime Python)"]
        TESTS["Pytest (Testes Unitários)"]
    end

    subgraph Memory ["Memória Volátil"]
        SQLITE[("SQLite :memory: (StaticPool)")]
    end

    subgraph Docker ["Docker Daemon"]
        subgraph Container ["kairos-postgres-16 (postgres:16-alpine)"]
            PG[(PostgreSQL 16 Server)]
            HEALTH["Healthcheck: pg_isready"]
        end
        VOLUME[("Volume Nomeado: kairos_pgdata")]
    end

    ENV -->|Configura| CLI
    CLI -->|QueuePool 5/10 + Pre-Ping| PG
    PG --- VOLUME
    PG --- HEALTH
    TESTS -->|StaticPool Isolado| SQLITE
```

### 2. Especificação do Descritor Docker (`docker-compose.yml`)

O descritor de infraestrutura padroniza os seguintes parâmetros operacionais:
*   **Imagem Base:** `postgres:16-alpine`, minimizando a superfície de ataque e o tamanho da imagem (~80MB).
*   **Nome do Container:** `kairos-postgres-16`.
*   **Porta:** Mapeamento explícito `${POSTGRES_PORT:-5432}:5432`.
*   **Persistência:** Volume nomeado `kairos_pgdata` montado em `/var/lib/postgresql/data`. O uso de volume nomeado gerenciado pelo Docker elimina problemas de permissão de sistema de arquivos NTFS/POSIX comuns em ambientes Windows com WSL2.
*   **Memória Compartilhada e Fuso Horário:** Diretiva `shm_size: '256mb'` para prevenir falhas de truncamento em joins/ordenações paralelas e variável de ambiente `TZ: America/Sao_Paulo` para alinhamento com o fuso oficial de Brasília (Portaria 671).
*   **Ajuste de Conexões do Servidor:** `command: ["postgres", "-c", "max_connections=200", "-c", "shared_buffers=256MB"]`.
*   **Healthcheck Nativo:** Execução periódica de `pg_isready -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-kairos_ponto}` com intervalo de 5 segundos, timeout de 3 segundos e 5 tentativas.
*   **Declaração de Volumes:** Bloco top-level explícito `volumes: kairos_pgdata:`.

### 3. Modelo de Configuração e Gestão de Variáveis (`.env`)

A aplicação utiliza `python-dotenv` para carregar as variáveis de ambiente no startup do processo. 
*   Um arquivo [.env.example](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/.env.example) é mantido no controle de versão contendo valores seguros para desenvolvimento.
*   O arquivo `.env` local é adicionado ao [.gitignore](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/.gitignore) para prevenir vazamento de credenciais.
*   **Precedência e Resolução Dinâmica de URL:** Em [backend/database.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/database.py), se `DATABASE_URL` não for fornecida explicitamente, ela é montada dinamicamente a partir de `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` e `POSTGRES_DB`, garantindo que alterações de porta em `POSTGRES_PORT` reflitam automaticamente na conexão do Python sem divergência.

Parâmetros canônicos:
```ini
# Ambiente de Execução (development | test | production)
ENVIRONMENT=development

# Credenciais e Endereçamento do PostgreSQL
POSTGRES_USER=postgres
POSTGRES_PASSWORD=silentenemy
POSTGRES_DB=kairos_ponto
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# URL Canônica do SQLAlchemy (opcional se as variáveis acima estiverem presentes)
DATABASE_URL=postgresql+psycopg2://postgres:silentenemy@localhost:5432/kairos_ponto

# Parâmetros de Dimensionamento do Pool de Conexões (Concorrência de Batidas HTTP)
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800
```

### 4. Gestão de Ciclo de Vida Assíncrono via `lifespan` do FastAPI

O arquivo [backend/main.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/main.py) remove a execução de `init_db()` na linha 43 e implementa um gerenciador de contexto `@asynccontextmanager async def lifespan(app: FastAPI)` com proteção contra condições de corrida:

1.  **Fase de Startup (Amortecimento de Conexão e DDL Protegido):**
    *   Tenta conectar ao PostgreSQL realizando até 5 tentativas com intervalo constante de 1 segundo para aguardar o término da inicialização do container Docker (`docker compose up -d && python run.py`).
    *   Se a conexão falhar após o período de tolerância, aborta o processo levantando `RuntimeError` com mensagem explicativa contendo os dados reais de conexão:
        ```text
        [ERRO FATAL DE PERSISTÊNCIA] Não foi possível estabelecer conexão com o PostgreSQL em {host}:{port}.
        Verifique se o container Docker está ativo executando: docker compose up -d
        ```
    *   **Lock Consultivo de Inicialização:** Adquire um lock consultivo de transação (`if IS_POSTGRES: SELECT pg_advisory_xact_lock(19842026);`) no PostgreSQL antes de invocar `init_db()`. Isso assegura que, em deploys com múltiplos workers Uvicorn (`--workers 4`), apenas o primeiro worker execute o DDL idempotente e as sementes iniciais, enquanto os demais aguardam a liberação do lock, eliminando erros de chave única duplicada em seeds.
2.  **Fase de Execução (Request Loop):**
    *   A API atende requisições adquirindo conexões a partir do pool gerenciado pelo SQLAlchemy.
3.  **Fase de Shutdown (Descarte Limpo de Recursos):**
    *   No encerramento do processo (SIGINT/SIGTERM), invoca explicitamente `engine.dispose()`, liberando os sockets TCP do client-side e encerrando as conexões do pool.

### 5. Camada de Conexão e Dimensionamento de Pool (`backend/database.py`)

A função `get_connection()` é padronizada para operar sobre a engine do SQLAlchemy para ambos os dialetos:

```python
def get_connection():
    raw_conn = engine.raw_connection()
    return SQLAlchemyCompatConnection(raw_conn, is_postgres=IS_POSTGRES)
```

Essa unificação resolve a desconexão arquitetural anterior: quando `DATABASE_URL="sqlite:///:memory:"`, a engine com `StaticPool` fornece conexões que compartilham a mesma base volátil em memória, sem recorrer ao arquivo em disco `DB_PATH`.

*   **Dialeto PostgreSQL:**
    *   Instanciado com `poolclass=QueuePool`.
    *   `pool_size=5`: Conexões permanentes mantidas no pool por worker.
    *   `max_overflow=10`: Conexões adicionais temporárias abertas sob picos (totalizando até 15 conexões por worker; em 4 workers, máximo de 60 conexões, bem abaixo do teto de 200 do servidor).
    *   `pool_timeout=30`: Timeout de espera por conexão livre.
    *   `pool_recycle=1800`: Reciclagem periódica a cada 30 minutos.
    *   `pool_pre_ping=True`: Teste ativo (`SELECT 1`) antes de entregar a conexão ao consumidor.
    *   `connect_args={"options": "-c lock_timeout=3000 -c statement_timeout=5000"}`.
*   **Dialeto SQLite (Exclusivo para Testes Unitários):**
    *   Instanciado com `connect_args={"check_same_thread": False}`.
    *   `poolclass=StaticPool` quando configurado como `:memory:`.

### 6. Mecânica de Serialização de NSR e Proteção de Concorrência

Para atender à Portaria MTP nº 671/2021 sem provocar saturação de pool por contenção de tabela inteira e sem quebrar o SQLite:

1.  **Lock Consultivo Transacional Nativo (`pg_advisory_xact_lock`):**
    Em [backend/database.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/database.py#L68-L71), a tradução de comandos transacionais em `_translate_sql` é ajustada:
    *   Quando `is_postgres` for `True`: traduz `"BEGIN IMMEDIATE"` para `"SELECT pg_advisory_xact_lock(1001);"`.
    *   Quando `is_postgres` for `False` (SQLite): mantém `"BEGIN IMMEDIATE"`.
    *   **Vantagens Arquiteturais:** Elimina a necessidade de criar tabelas auxiliares (`controle_nsr`), não interfere com leituras normais na tabela `marcacoes`, não quebra a sintaxe do SQLite em testes e serializa com exatidão a seção crítica de atribuição de NSR.
2.  **Preservação da Cadeia Criptográfica de Hashes:**
    Como a transação atômica opera diretamente sobre a sequência natural de `marcacoes`, a leitura de `obter_ultimo_registro_cadeia()` dentro do lock obtém atomicamente o `nsr` e o `hash_sha256` anteriores, garantindo o cálculo do hash Tipo 7 da Portaria 671 sem risco de descompasso.
3.  **Encapsulamento Transacional Seguro no Domínio:**
    Em [backend/domains/rep_p.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/backend/domains/rep_p.py), o fluxo de registro é envolvido em tratamento defensivo estruturado:
    ```python
    try:
        repo.iniciar_transacao_nsr()
        ultimo = repo.obter_ultimo_registro_cadeia()
        novo_nsr = (ultimo["nsr"] + 1) if ultimo else 1
        hash_prev = ultimo["hash_sha256"] if ultimo else Portaria671AFD.GENESIS_HASH
        
        # Cálculo de hash sob a proteção do lock consultivo
        hash_sha256 = Portaria671AFD.gerar_hash_registro(...)
        
        repo.inserir_marcacao(..., nsr=novo_nsr, hash_sha256=hash_sha256)
        repo.confirmar_transacao()
    except Exception:
        repo.desfazer_transacao()
        raise
    finally:
        repo.fechar()
    ```
    Isso assegura que, em caso de erro, `conn.rollback()` e `conn.close()` sejam disparados no bloco `finally`, prevenindo conexões órfãs no pool.

```mermaid
sequenceDiagram
    autonumber
    actor Colaborador as Colaborador / App
    participant API as Endpoint REP-P (FastAPI)
    participant Engine as Cálculo Prévio (Geo/Bio)
    participant Pool as SQLAlchemy QueuePool
    participant PG as PostgreSQL 16 (Tabela marcacoes)

    Colaborador->>API: POST /api/ponto/registrar
    API->>Engine: Valida coordenadas GPS e Biometria Facial
    Engine-->>API: Validação Aprovada
    API->>Pool: Requisita Conexão (Sob Demanda)
    Pool-->>API: Conexão Concedida
    API->>PG: Inicia Transação + SELECT pg_advisory_xact_lock(1001)
    PG-->>API: Lock Consultivo Adquirido
    API->>PG: SELECT nsr, hash_sha256 FROM marcacoes ORDER BY nsr DESC LIMIT 1
    PG-->>API: Último Registro (NSR N, Hash H)
    API->>API: Calcula Hash SHA-256 encadeado com NSR N+1 e Hash H
    API->>PG: INSERT INTO marcacoes (nsr=N+1, hash_sha256=H_novo, ...)
    API->>PG: COMMIT (Libera pg_advisory_xact_lock)
    API->>Pool: Libera Conexão de Volta ao Pool
    API-->>Colaborador: Retorna HTTP 200 + Comprovante de Registro
```

### 7. Isolamento da Suíte de Testes e Validação Contratual

1.  **Isolamento Unitário:** Em [tests/conftest.py](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/tests/conftest.py), se `DATABASE_URL` não tiver sido previamente injetada no ambiente, o módulo define no top-level:
    ```python
    import os
    if "DATABASE_URL" not in os.environ:
        os.environ["ENVIRONMENT"] = "test"
        os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    ```
    Uma fixture `@pytest.fixture(scope="session", autouse=True)` execute `init_db()` uma única vez para criar o schema em `:memory:`. Uma fixture com escopo de função (`scope="function", autouse=True`) executa a limpeza rápida entre testes via `reset_ambiente()`, garantindo o isolamento do estado do banco entre cada teste.
2.  **Testes Contratuais de Integração no CI:** Cria-se a suíte `tests/integration/test_postgres_contracts.py` marcada com `@pytest.mark.integration`. Esta suíte executa contra o container PostgreSQL ativo para validar:
    *   A camada de tradução SQL (`_translate_sql`: placeholders `%s`, `RETURNING id`, `ON CONFLICT DO NOTHING`);
    *   O teste de concorrência com 20 batidas simultâneas utilizando `concurrent.futures.ThreadPoolExecutor(max_workers=4)`.

---

## Alternatives Considered

### Alternative A: Manter Fallback Silencioso para SQLite em Falha de Conexão

*   **Pros**: Permite que a aplicação inicie mesmo se o Docker ou PostgreSQL estiverem indisponíveis na máquina do desenvolvedor; zero atrito inicial para quem não tem Docker configurado.
*   **Cons**: Oculta falhas de infraestrutura dos operadores do sistema; cria divisão oculta do livro contábil (*split-brain ledger*), gravando marcações em arquivos SQLite isolados; quebra a unicidade e continuidade do NSR e o encadeamento de hashes SHA-256 exigidos pela Portaria MTP nº 671/2021.
*   **Reason for Rejection**: O risco de quebra de compliance fiscal trabalhista da Portaria 671 e a perda de rastreabilidade contábil de ponto tornam inaceitável qualquer fallback silencioso em ambiente de aplicação ativa. A aplicação deve ser *fail-fast*.

### Alternative B: Implementar Framework de Migrações Declarativas (Alembic) Imediatamente

*   **Pros**: Gera histórico formal e versionado de modificações de schema (`upgrade()` e `downgrade()`); permite alterações incrementais de colunas sem recriar o banco de dados.
*   **Cons**: Adiciona complexidade desnecessária nesta etapa (módulo `alembic/`, arquivos de versão, comandos extras de deploy); não há dados legados em produção que justifiquem migração estrutural no momento.
*   **Reason for Rejection**: Princípio YAGNI (You Aren't Gonna Need It). O banco de dados subirá do zero no container Docker e as instruções DDL idempotentes em `init_db()` (`CREATE TABLE IF NOT EXISTS`) já garantem a integridade das tabelas e a carga das sementes iniciais sem introduzir overhead de migrações nesta fase.

### Alternative C: Exigir Execução de Testes Unitários Exclusivamente contra Container PostgreSQL

*   **Pros**: Garante paridade total de dialeto e execução de locks nativos em todos os testes; elimina chance de discrepância sintática entre testes e produção.
*   **Cons**: Aumenta substancialmente o tempo de execução da suíte de testes; torna obrigatória a execução contínua do Docker durante ciclos rápidos de TDD; contraria a diretriz aprovada na [ADR-001](file:///c:/Users/Liandra/Documents/Dev/Kair%C3%B3s/docs/adr/ADR-001-stack-tecnologica.md) de testes leves e ágeis.
*   **Reason for Rejection**: Preservar o ciclo de feedback rápido de TDD é prioritário para a produtividade da equipe. O SQLite em memória atende adequadamente à validação de regras de negócio da CLT e contratos de API, enquanto testes contratuais de integração dedicados no CI garantem a fidelidade semântica do PostgreSQL.

---

## Non-Functional Requirements

### 1. Segurança e Gestão de Segredos
*   Nenhuma credencial ou string de conexão com senha poderá constar em código versionado.
*   O arquivo `.env` deve ser obrigatoriamente ignorado pelo Git no `.gitignore`.
*   O arquivo `.env.example` conterá exclusivamente parâmetros para ambiente local de desenvolvimento com credenciais descartáveis.

### 2. Concorrência, Latência e Dimensionamento
*   **Janela de Retenção do Lock de NSR:** A janela de bloqueio consultivo sob `pg_advisory_xact_lock(1001)` deve ter meta de latência calibrada inferior a 10 ms (p95) em ambiente de referência com escrita de WAL em container.
*   **Capacidade de Atendimento Concorrente:** O pool de conexões com 5 conexões permanentes e até 10 em overflow por worker (totalizando 60 conexões em 4 workers) suportará o fluxo concorrente sem exceder o limite do servidor configurado em `max_connections=200`.
*   **Proteção contra Travamento em Cascata:** A engine deve configurar `connect_args={"options": "-c lock_timeout=3000 -c statement_timeout=5000"}` para abortar rapidamente qualquer transação que exceda o tempo tolerável de espera por locks.

### 3. Confiabilidade e Resiliência de Infraestrutura
*   O container PostgreSQL possuirá verificação de integridade periódica com `pg_isready`.
*   A alocação de `shm_size: 256mb` previne esgotamento de memória compartilhada em queries de relatório.
*   O volume persistente `kairos_pgdata` garante sobrevivência dos dados fiscais entre recriações de containers (`docker compose down` e `docker compose up`).

### 4. Observabilidade e Telemetria
*   **Métricas do Pool de Conexões:** Exposição de telemetria básica de sockets do SQLAlchemy via logs com nível `WARNING` caso a fila do pool atinja overflow.
*   **Logs Estruturados:** Registro do tempo de conexão e versão do PostgreSQL no startup do `lifespan`.

---

## Risks & Mitigations

### 1. Saturação do Pool sob Picos de Marcações Simultâneas
*   **Risco:** Rajadas de batidas simultâneas no início de turno geram enfileiramento de requisições e possível timeout de pool.
*   **Mitigação:** Eliminação do lock de tabela ampla em favor de lock consultivo transacional `pg_advisory_xact_lock(1001)`, alocação sob demanda da conexão de escrita e configuração de `max_connections=200` no PostgreSQL.

### 2. Conexões Órfãs com Lock Retido por Exceções de Aplicação
*   **Risco:** Falha de rede ou erro inesperado de parsing após aquisição de lock deixa transação aberta retendo lock exclusivo.
*   **Mitigação:** Encapsulamento de toda a transação em bloco `try ... except: repo.desfazer_transacao() ... finally: repo.fechar()` executando `conn.rollback()` e `conn.close()` incondicionalmente, além do `lock_timeout=3000` nativo do Postgres.

### 3. Colisão de Inicialização entre Múltiplos Workers Uvicorn
*   **Risco:** 4 workers Uvicorn executando `init_db()` ao mesmo tempo no startup disparam inserts concorrentes e falham por chave única duplicada em seeds.
*   **Mitigação:** Execução do DDL e sementes protegida por lock consultivo distribuído (`if IS_POSTGRES: SELECT pg_advisory_xact_lock(19842026);`), serializando a inicialização entre workers.

### 4. Ponto de Não-Retorno e Procedimento de Rollback
*   **Risco:** Reverter a aplicação para SQLite após o início da operação em PostgreSQL gera perda de registros fiscais e quebra de sequência de NSR.
*   **Mitigação:** Declarar formalmente o *point of no return* após a promoção do PostgreSQL para ambiente ativo. Em caso de contingência extrema, as marcações do PostgreSQL devem ser migradas via script reverso antes de apontar a aplicação novamente para um arquivo SQLite.

### 5. Divergência de Fuso Horário Legal
*   **Risco:** Containers Linux registrando marcações em UTC em vez do horário oficial de Brasília (Portaria 671).
*   **Mitigação:** Injeção explícita de `TZ: America/Sao_Paulo` no `docker-compose.yml`.

---

## Open Questions

Nenhuma questão de arquitetura em aberto. Todas as decisões de persistência, volumetria, concorrência e mitigação de riscos foram resolvidas e aprovadas na auditoria.

---

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `docker-compose.yml` (Create)
*   **Type / Scope:** Infraestrutura de Containers Docker
*   **Proposed Changes:**
    *   Definir serviço `db` utilizando a imagem `postgres:16-alpine`.
    *   Definir container name fixo `kairos-postgres-16`.
    *   Configurar variáveis com fallback: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` e `TZ: America/Sao_Paulo`.
    *   Configurar `shm_size: '256mb'`.
    *   Definir `command: ["postgres", "-c", "max_connections=200", "-c", "shared_buffers=256MB"]`.
    *   Mapear porta `${POSTGRES_PORT:-5432}:5432`.
    *   Definir volume nomeado `kairos_pgdata:/var/lib/postgresql/data`.
    *   Definir healthcheck com `test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-kairos_ponto}"]`, `interval: 5s`, `timeout: 3s`, `retries: 5`.
    *   Declarar volume top-level `volumes: kairos_pgdata:`.

#### 2. `.env.example` (Create)
*   **Type / Scope:** Modelo de Configuração de Ambiente
*   **Proposed Changes:**
    *   Disponibilizar template com: `ENVIRONMENT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `DATABASE_URL`, `DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=10`, `DB_POOL_TIMEOUT=30`, `DB_POOL_RECYCLE=1800`.
    *   Documentar instruções de cópia para `.env` no cabeçalho do arquivo.

#### 3. `requirements.txt` (Modify)
*   **Type / Scope:** Gerenciamento de Dependências Python
*   **Proposed Changes:**
    *   Assegurar a presença da dependência `python-dotenv>=1.0.1`. (Nota: `psycopg2-binary>=2.9.9` já consta no arquivo).

#### 4. `backend/database.py` (Modify)
*   **Type / Scope:** Camada de Conexão e Abstração DB-API
*   **Proposed Changes:**
    *   Importar e executar `load_dotenv()` no topo do arquivo.
    *   Remover a constante `DEFAULT_PG_URL` e o bloco `try/except` de fallback silencioso para `sqlite:///pontos.db`.
    *   Implementar montagem dinâmica de `DATABASE_URL` a partir de `POSTGRES_*` caso a string consolidada não seja informada.
    *   Se `DATABASE_URL` não for resolvível e `ENVIRONMENT != "test"`, levantar `RuntimeError` orientando a configuração do `.env` ou a execução de `docker compose up -d`.
    *   Padronizar `get_connection()` para utilizar `engine.raw_connection()` para ambos os dialetos (PostgreSQL e SQLite).
    *   Configurar a criação da engine condicionalmente:
        *   Se PostgreSQL: `QueuePool(pool_size=5, max_overflow=10, pool_timeout=30, pool_recycle=1800, pool_pre_ping=True)` com `connect_args={"options": "-c lock_timeout=3000 -c statement_timeout=5000"}`.
        *   Se SQLite em memória (`sqlite:///:memory:`): `poolclass=StaticPool, connect_args={"check_same_thread": False}`.
    *   Em `_translate_sql`, traduzir `"BEGIN IMMEDIATE"` para `"SELECT pg_advisory_xact_lock(1001);"` quando `is_postgres` for `True`, mantendo `"BEGIN IMMEDIATE"` quando for `False`.
    *   Sanear comentários desatualizados substituindo referências a "PostgreSQL 18" por "PostgreSQL 16".

#### 5. `backend/core/ports.py` (Modify)
*   **Type / Scope:** Contratos de Interfaces da Camada de Domínio (Ports)
*   **Proposed Changes:**
    *   Garantir a declaração formal dos métodos transacionais no protocolo `RepPRepositoryPort`:
        ```python
        def iniciar_transacao_nsr(self) -> None: ...
        def confirmar_transacao(self) -> None: ...
        def desfazer_transacao(self) -> None: ...
        def fechar(self) -> None: ...
        ```

#### 6. `backend/repositories/sql_repositories.py` (Modify)
*   **Type / Scope:** Implementação Concreta de Repositórios SQL
*   **Proposed Changes:**
    *   Implementar `desfazer_transacao(self)` executando `self._conn.rollback()`.
    *   Implementar `fechar(self)` executando `self._conn.close()`.
    *   Garantir que `iniciar_transacao_nsr()` utilize a conexão ativa executando a transação atômica traduzida pelo cursor.

#### 7. `backend/domains/rep_p.py` (Modify)
*   **Type / Scope:** Domínio de Coleta de Ponto REP-P
*   **Proposed Changes:**
    *   Refatorar o fluxo de persistência da marcação em `_gravar_ponto_core` para utilizar bloco estruturado:
        ```python
        try:
            repo.iniciar_transacao_nsr()
            ultimo = repo.obter_ultimo_registro_cadeia()
            novo_nsr = (ultimo["nsr"] + 1) if ultimo else 1
            hash_prev = ultimo["hash_sha256"] if ultimo else Portaria671AFD.GENESIS_HASH
            hash_sha256 = Portaria671AFD.gerar_hash_registro(..., nsr=novo_nsr, hash_anterior=hash_prev)
            
            repo.inserir_marcacao(..., nsr=novo_nsr, hash_sha256=hash_sha256)
            repo.confirmar_transacao()
        except Exception:
            repo.desfazer_transacao()
            raise
        finally:
            repo.fechar()
        ```

#### 8. `backend/main.py` (Modify)
*   **Type / Scope:** Ponto de Entrada da API FastAPI e Ciclo de Vida
*   **Proposed Changes:**
    *   **Remover a chamada direta `init_db()` na linha 43 do escopo global do módulo.**
    *   Implementar o gerenciador de ciclo de vida assíncrono `@asynccontextmanager async def lifespan(app: FastAPI)`.
    *   No startup do `lifespan`: executar até 5 tentativas de conexão com intervalo de 1 segundo (janela limite de 5 segundos); se falhar, registrar log crítico orientando `docker compose up -d` e abortar com `RuntimeError`.
    *   Se conectar com sucesso: se `IS_POSTGRES`, executar `SELECT pg_advisory_xact_lock(19842026);` e invocar `init_db()`, prevenindo condições de corrida entre workers Uvicorn.
    *   No shutdown do `lifespan`: invocar `engine.dispose()` para encerrar as conexões abertas no pool.
    *   Passar `lifespan=lifespan` na instanciação do `FastAPI()`.

#### 9. `reset_ambiente.py` (Modify)
*   **Type / Scope:** Utilitário de Limpeza e Reset de Banco
*   **Proposed Changes:**
    *   Carregar variáveis via `load_dotenv()` no início da execução.
    *   Manter a limpeza condicional por dialeto já existente (`TRUNCATE TABLE ... RESTART IDENTITY CASCADE` no PostgreSQL e `DELETE FROM` com reset de `sqlite_sequence` no SQLite).
    *   Sanear docstrings substituindo "PostgreSQL 18" por "PostgreSQL 16".

#### 10. `tests/conftest.py` (Create)
*   **Type / Scope:** Configuração Global da Suíte de Testes Pytest
*   **Proposed Changes:**
    *   Definir no top-level do módulo (se não previamente injetado no ambiente):
        `os.environ["ENVIRONMENT"] = "test"` e `os.environ["DATABASE_URL"] = "sqlite:///:memory:"`.
    *   Disponibilizar fixture `@pytest.fixture(scope="session", autouse=True)` que executa `init_db()` para criar o schema inicial no SQLite em memória.
    *   Disponibilizar fixture `@pytest.fixture(scope="function", autouse=True)` que executa `reset_ambiente()` para garantir o isolamento do estado do banco entre cada teste.

#### 11. `tests/integration/test_postgres_contracts.py` (Create)
*   **Type / Scope:** Suíte de Testes Contratuais de Integração
*   **Proposed Changes:**
    *   Criar testes marcados com `@pytest.mark.integration` executados contra o container PostgreSQL para validar:
        1. As traduções de SQL (`_translate_sql`: placeholders `%s`, `RETURNING id`, `ON CONFLICT DO NOTHING`);
        2. A concorrência de NSR: teste disparando 20 batidas simultâneas com `concurrent.futures.ThreadPoolExecutor(max_workers=4)`, verificando ausência de lacunas no NSR e ausência de timeouts.

#### 12. `docs/adr/ADR-005-postgresql-docker-infraestrutura.md` (Create)
*   **Type / Scope:** Registro Formal de Decisão de Arquitetura (ADR)
*   **Proposed Changes:**
    *   Registrar a ADR-005 formalizando a escolha do PostgreSQL 16 Alpine via Docker Compose, o princípio *fail-fast*, o dimensionamento do `QueuePool(5, 10)`, a serialização de NSR via lock consultivo transacional `pg_advisory_xact_lock` e o isolamento de SQLite em testes unitários.

---

### Verification Plan

#### 1. Validação do Descritor Docker
*   **Comando:** `docker compose config`
*   **Critério de Sucesso:** Validação da sintaxe do YAML sem erros e resolução correta das variáveis de ambiente.
*   **Comando:** `docker compose up -d`
*   **Critério de Sucesso:** Container `kairos-postgres-16` inicializado e status do healthcheck alterado para `(healthy)`.

#### 2. Validação do Comportamento Fail-Fast
*   **Cenário:** Parar o container do banco (`docker compose stop db`).
*   **Comando:** Iniciar a API via Python (`python run.py`).
*   **Critério de Sucesso:** A aplicação tenta conectar durante 5s, encerra com código diferente de zero, exibe no terminal mensagem de erro com instrução clara para executar `docker compose up -d` e **não** cria o arquivo `pontos.db`.

#### 3. Validação de Conectividade e Carga Inicial (Seeds)
*   **Cenário:** Container em execução (`docker compose up -d`).
*   **Comando:** Iniciar a API (`python run.py`).
*   **Critério de Sucesso:** Log emitido indicando conexão estabelecida com PostgreSQL 16, tabelas criadas e registros de empresa e administrador padrão inseridos.

#### 4. Validação de Concorrência de NSR e Contratos do PostgreSQL
*   **Comando:** `pytest tests/integration/test_postgres_contracts.py -v -m integration`
*   **Critério de Sucesso:** 100% dos testes contratuais passam contra o container PostgreSQL, incluindo as 20 batidas simultâneas retornando NSRs sequenciais contínuos, sem repetições nem lacunas, e sem ocorrência de timeouts no pool.

#### 5. Validação de Isolamento da Suíte de Testes Unitários
*   **Cenário:** Container Docker desligado (`docker compose stop db`).
*   **Comando:** Executar a suíte de testes (`pytest tests -m "not integration"`).
*   **Critério de Sucesso:** 100% dos testes unitários executam e passam em memória (`:memory:`), sem falhas de rede.

#### 6. Validação do Script de Reset
*   **Comando:** `python reset_ambiente.py`
*   **Critério de Sucesso:** Execução do `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` com sucesso no PostgreSQL e recriação dos dados semente com IDs 1..N exatos.

---

*Drafted with EGM*
