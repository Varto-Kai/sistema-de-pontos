# Configuração e Infraestrutura PostgreSQL 16 com Docker Compose

*   **Author:** Victor Lacerda
*   **Status:** Draft
*   **Date:** 2026-11-09

--------------------------------------------------------------------------------

## Overview

Este documento estabelece o design técnico formal para a transição e padronização da camada de persistência do **Kairós** para **PostgreSQL 16 corporativo via Docker Compose**. 

O Kairós opera como um Registrador Eletrônico de Ponto por Programa (REP-P) e Programa de Tratamento de Registro de Ponto (PTRP) sob estrita conformidade com a Portaria MTP nº 671/2021 e CLT. O projeto exige garantia transacional ACID estrita, integridade inegociável da cadeia de hashes SHA-256 e geração sequencial contínua do Número Sequencial de Registro (NSR) sem lacunas.

Esta especificação define o provisionamento reproduzível do banco de dados em container, a parametrização de ambiente com `.env`, a eliminação definitiva do fallback silencioso para SQLite em favor do princípio *fail-fast*, o dimensionamento do pool de conexões para concorrência de batidas com lock de tabela, o gerenciamento de ciclo de vida assíncrono via `lifespan` do FastAPI e o isolamento de SQLite em memória estritamente para a suíte de testes unitários.

## The Problem

Atualmente, `backend/database.py` possui credenciais e URLs hardcoded no código-fonte (`DEFAULT_PG_URL = "postgresql+psycopg2://postgres:silentenemy@localhost:5432/kairos_ponto"`) e implementa um bloco `try/except` que mascara falhas de conectividade com o PostgreSQL: caso a conexão falhe, o sistema silenciosamente faz fallback para um banco de arquivo local `sqlite:///pontos.db`.

Em um sistema fiscal REP-P/PTRP regido pela Portaria 671, essa estratégia introduz vulnerabilidades críticas:
1. **Divergência de Registros Fiscais (Split-Brain Ledger):** Se o banco de dados principal sofrer instabilidade ou estiver desligado, a aplicação passa a gravar marcações em arquivos SQLite locais dispersos na máquina do operador, quebrando a unicidade e a continuidade da auditoria contábil.
2. **Lacunas e Quebra de Integridade Criptográfica de NSR:** A alternância não controlada entre SQLite e PostgreSQL corrompe a sequência contínua de NSR e o encadeamento de hashes SHA-256 do AFD (Arquivo Fonte de Dados), gerando infrações trabalhistas graves.
3. **Fricção de Onboarding e Inconsistência de Ambiente:** Não há descritor de infraestrutura (Docker Compose) padronizado no repositório, obrigando desenvolvedores a configurar instâncias locais de banco de maneira manual e discrepante.
4. **Vazamento e Concorrência de Conexões:** As rotinas de DDL e seed rodam em escopo global de importação de módulos Python, sem gestão formal de ciclo de vida (startup/shutdown) e sem proteção contra conexões zumbis retendo locks exclusivos de tabela (`LOCK TABLE marcacoes`).

A solução proposta elimina o fallback silencioso, estabelece um ambiente Docker Compose estável e determinístico, dimensiona o pool de conexões para operações concorrentes e isola os testes automatizados.

## Goals

*   **G1 - Provisionamento Determinístico via Docker Compose:** Disponibilizar um arquivo `docker-compose.yml` padronizado executando `postgres:16-alpine`, com volume persistente nomeado (`kairos_pgdata`), mapeamento da porta `5432:5432` e verificação de integridade nativa (*healthcheck* via `pg_isready`).
*   **G2 - Execução Fail-Fast Estrita:** Eliminar qualquer fallback silencioso para SQLite em runtime da aplicação (desenvolvimento ou produção). A API deve recusar iniciar e abortar com erro claro e acionável se o PostgreSQL configurado não responder.
*   **G3 - Parametrização Centralizada via Ambiente:** Padronizar a leitura de credenciais e parâmetros de conexão a partir de arquivo `.env` gerenciado por `python-dotenv`, fornecendo um template `.env.example` documentado.
*   **G4 - Pool Otimizado para Concorrência e Lock de NSR:** Configurar a engine SQLAlchemy com `QueuePool(pool_size=10, max_overflow=20, pool_timeout=30, pool_recycle=1800, pool_pre_ping=True)` para suportar picos de 30 conexões simultâneas e garantir liberação imediata do lock `SHARE ROW EXCLUSIVE` da tabela `marcacoes`.
*   **G5 - Ciclo de Vida Controlado via Lifespan do FastAPI:** Migrar a execução de DDL idempotente (`init_db`) e carga de seeds para o hook assíncrono `lifespan` no startup da aplicação, garantindo o descarte limpo do pool (`engine.dispose()`) no encerramento (shutdown).
*   **G6 - Isolamento Ágil da Suíte de Testes:** Garantir que a suíte `pytest` execute por padrão contra SQLite em memória (`sqlite:///:memory:`), mantendo o tempo de execução total em milissegundos sem dependência obrigatória do Docker ativo.
*   **G7 - Sincronização de Utilitários de Limpeza:** Atualizar o utilitário `reset_ambiente.py` para carregar as variáveis do `.env` e operar tanto em PostgreSQL quanto em SQLite de maneira determinística.

## Non-Goals

*   **NG1 - Sistema de Migração Declarativa (Alembic):** Não faz parte deste escopo a introdução de frameworks de migração de schema como Alembic. O banco iniciará limpo e a idempotência estrutural continuará gerida pelas instruções DDL de `init_db()`.
*   **NG2 - Provedores de Banco Gerenciado em Nuvem:** Não faz parte deste escopo o provisionamento de infraestrutura em nuvem (ex.: AWS RDS, Supabase, Neon) ou infraestrutura como código (Terraform). O foco é o ambiente corporativo conteinerizado local.
*   **NG3 - Refatoração Completa da Camada de Acesso a Dados:** Manter intacta a camada de compatibilidade DB-API (`SQLAlchemyCompatCursor` e `SQLAlchemyCompatConnection`), preservando as consultas parametrizadas existentes em `backend/repositories/`.

## Open Questions

Nenhuma questão de arquitetura em aberto. Todas as decisões de persistência, volumetria e ciclo de vida foram alinhadas e aprovadas na etapa de ideação conceitual.

## Critical User Journeys (CUJs)

### CUJ 1: Onboarding e Inicialização Local do Ambiente
*   **Given**: O desenvolvedor clonou o repositório Kairós em um ambiente com Docker instalado.
*   **When**: O desenvolvedor copia `.env.example` para `.env`, executa `docker compose up -d` e inicia a aplicação FastAPI (`python run.py`).
*   **Then**: O container PostgreSQL 16 é iniciado e atinge estado saudável (*healthy*); o FastAPI conecta ao banco durante o startup do `lifespan`, cria as tabelas e insere os registros base (empresa e administrador) sem intervenção manual.

### CUJ 2: Detecção Fail-Fast de Indisponibilidade do Banco
*   **Given**: O container Docker do PostgreSQL está desligado ou inacessível na porta configurada.
*   **When**: O operador ou desenvolvedor tenta iniciar o servidor FastAPI (`python run.py`).
*   **Then**: A aplicação aborta a inicialização imediatamente emitindo um `RuntimeError` com mensagem explicativa e instrução acionável (`docker compose up -d`), sem gerar arquivos `pontos.db` nem executar em modo degradado.

### CUJ 3: Batida de Ponto Concorrente com Lock de Tabela e Atribuição de NSR
*   **Given**: Múltiplos colaboradores registram marcações de ponto no mesmo segundo via endpoint REP-P.
*   **When**: Cada requisição obtém uma conexão do `QueuePool` e chama `iniciar_transacao_nsr()`.
*   **Then**: A transação adquire o lock `SHARE ROW EXCLUSIVE` na tabela `marcacoes`, obtém o último NSR de forma atômica, calcula e insere o próximo NSR contínuo sem lacunas e encerra a transação em menos de 2 ms, liberando a conexão de volta ao pool.

### CUJ 4: Execução Isolada e Ultrarrápida da Suíte de Testes
*   **Given**: O desenvolvedor ou esteira de CI executa `pytest` sem ter o container Docker do PostgreSQL ativo.
*   **When**: A suíte de testes unitários é disparada.
*   **Then**: A fixture global do `pytest` configura `DATABASE_URL=sqlite:///:memory:`, executa todos os testes de regras de negócio e cálculo trabalhista CLT em milissegundos e finaliza sem dependência de portas de rede ou serviços externos.


--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Visão Geral da Arquitetura de Persistência

A infraestrutura adota a topologia onde o PostgreSQL 16 Alpine roda isolado em um container gerenciado pelo Docker Compose, com armazenamento persistente desacoplado do ciclo de vida do container e acessível na porta padrão 5432.

```mermaid
flowchart TD
    subgraph Host ["Máquina Host / Desenvolvedor"]
        ENV[".env / Variáveis de Ambiente"]
        CLI["FastAPI / Uvicorn (Runtime Python)"]
        TESTS["Pytest (Testes Unitários)"]
    end

    subgraph Memory ["Memória Volátil"]
        SQLITE[("SQLite :memory:")]
    end

    subgraph Docker ["Docker Daemon"]
        subgraph Container ["kairos-postgres-16 (postgres:16-alpine)"]
            PG[(PostgreSQL 16 Server)]
            HEALTH["Healthcheck: pg_isready"]
        end
        VOLUME[("Volume Nomeado: kairos_pgdata")]
    end

    ENV -->|Configura| CLI
    CLI -->|QueuePool 10/20 + Pre-Ping| PG
    PG --- VOLUME
    PG --- HEALTH
    TESTS -->|StaticPool (Isolado)| SQLITE
```

### 2. Especificação do Descritor Docker (`docker-compose.yml`)

O descritor de infraestrutura padroniza os seguintes parâmetros operacionais:
*   **Imagem Base:** `postgres:16-alpine`, minimizando a superfície de ataque e o tamanho da imagem (~80MB).
*   **Nome do Container:** `kairos-postgres-16`.
*   **Porta:** Mapeamento explícito `${POSTGRES_PORT:-5432}:5432`.
*   **Persistência:** Volume nomeado `kairos_pgdata` montado em `/var/lib/postgresql/data`. O uso de volume nomeado gerenciado pelo Docker elimina problemas de permissão de sistema de arquivos NTFS/POSIX comuns em ambientes Windows com WSL2.
*   **Healthcheck Nativo:** Execução periódica de `pg_isready -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-kairos_ponto}` com intervalo de 5 segundos, timeout de 3 segundos e 5 tentativas.

### 3. Modelo de Configuração e Gestão de Variáveis (`.env`)

A aplicação utiliza `python-dotenv` para carregar as variáveis de ambiente no startup do processo. 
*   Um arquivo `.env.example` é mantido no controle de versão contendo valores seguros para desenvolvimento.
*   O arquivo `.env` local é adicionado ao `.gitignore` para prevenir vazamento de credenciais.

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

# URL Canônica do SQLAlchemy (psycopg2)
DATABASE_URL=postgresql+psycopg2://postgres:silentenemy@localhost:5432/kairos_ponto

# Parâmetros de Dimensionamento do Pool (Portaria 671)
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800
```

### 4. Gestão de Ciclo de Vida Assíncrono via `lifespan` do FastAPI

O arquivo `backend/main.py` substitui os eventos legados de startup por um gerenciador de contexto `@asynccontextmanager async def lifespan(app: FastAPI)`:

1.  **Fase de Startup (Validação Fail-Fast e Schema):**
    *   Verifica a variável `DATABASE_URL`. Em ambiente que não seja de teste, se a variável estiver ausente ou o banco PostgreSQL estiver inacessível, aborta o processo levantando `RuntimeError` com mensagem explicativa:
        ```text
        [ERRO FATAL DE PERSISTÊNCIA] Não foi possível estabelecer conexão com o PostgreSQL em localhost:5432.
        Verifique se o container Docker está ativo executando: docker compose up -d
        ```
    *   Executa `init_db()` de forma controlada para aplicar o DDL idempotente (`CREATE TABLE IF NOT EXISTS`) e inserir os dados base (empresa, rubricas de folha e usuários padrão).
2.  **Fase de Execução (Request Loop):**
    *   A API atende requisições adquirindo conexões a partir do pool gerenciado pelo SQLAlchemy.
3.  **Fase de Shutdown (Descarte Limpo de Recursos):**
    *   No encerramento do processo (SIGINT/SIGTERM), invoca explicitamente `engine.dispose()`, fechando todas as conexões do pool e prevenindo locks transacionais órfãos no PostgreSQL.

### 5. Camada de Conexão e Dimensionamento de Pool (`backend/database.py`)

A criação do SQLAlchemy `engine` é condicionada ao dialeto e ambiente:

*   **Dialeto PostgreSQL:**
    *   Instanciado com `poolclass=QueuePool`.
    *   `pool_size=10`: Conexões ativas permanentes mantidas no pool.
    *   `max_overflow=20`: Conexões adicionais temporárias abertas sob surtos de carga concorrente (totalizando até 30 conexões ativas simultâneas).
    *   `pool_timeout=30`: Segundos de espera máxima por uma conexão livre antes de levantar erro de timeout.
    *   `pool_recycle=1800`: Reciclagem periódica de conexões a cada 30 minutos para mitigar problemas com firewalls ou timeouts de idle do servidor.
    *   `pool_pre_ping=True`: Execução de um comando leve de teste (`SELECT 1`) antes de entregar qualquer conexão ao consumidor, descartando silenciosamente conexões rompidas pelo encerramento de containers.
*   **Dialeto SQLite (Exclusivo para Testes Unitários):**
    *   Instanciado com `connect_args={"check_same_thread": False}`.
    *   `poolclass=StaticPool` quando configurado como `:memory:`, garantindo que todas as threads de teste compartilhem a mesma base em memória durante o ciclo de teste.

### 6. Mecânica de Serialização de NSR e Proteção de Concorrência

Para atender à Portaria MTP nº 671/2021 (Art. 74/80 - NSR sequencial, ininterrupto e sem lacunas), a camada `SQLAlchemyCompatCursor` traduz automaticamente a chamada `BEGIN IMMEDIATE` para:
```sql
LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE;
```

Essa diretiva bloqueia modificações concorrentes na tabela `marcacoes` por outras transações, permitindo que apenas uma requisição por vez leia o último NSR (`SELECT MAX(nsr)`) e insira o próximo registro.

Para mitigar contenção de conexões no `QueuePool`:
*   As etapas de pré-processamento (validação de token JWT, verificação biométrica facial e cálculo de raio geográfico por Haversine) são executadas antes de requisitar a transação de banco.
*   A janela de retenção do lock de tabela é restrita estritamente ao cálculo do NSR e persistência do registro (< 2 milissegundos).
*   Em caso de exceção durante a persistência, o bloco `finally` garante a execução imediata de `rollback()` e fechamento da conexão DB-API, devolvendo-a ao pool.

```mermaid
sequenceDiagram
    autonumber
    actor Colaborador as Colaborador / App
    participant API as Endpoint REP-P (FastAPI)
    participant Engine as Cálculo Prévio (Hash/Geo/Bio)
    participant Pool as SQLAlchemy QueuePool
    participant PG as PostgreSQL 16 (Tabela marcacoes)

    Colaborador->>API: POST /api/ponto/registrar
    API->>Engine: Valida coordenadas GPS e Biometria Facial
    Engine-->>API: Validação Aprovada
    API->>Pool: Requisita Conexão
    Pool-->>API: Conexão Concedida
    API->>PG: Inicia Transação + LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE
    Note over API,PG: Início da Janela Crítica de Lock (< 2 ms)
    API->>PG: SELECT MAX(nsr) FROM marcacoes
    PG-->>API: Último NSR = N
    API->>PG: INSERT INTO marcacoes (nsr=N+1, ...)
    API->>PG: COMMIT
    Note over API,PG: Fim da Janela Crítica de Lock
    API->>Pool: Libera Conexão de Volta ao Pool
    API-->>Colaborador: Retorna HTTP 200 + Comprovante de Registro
```

### 7. Isolamento da Suíte de Testes Automatizados

Em `tests/conftest.py`, a fixture global de inicialização de teste garante a independência do ambiente de desenvolvimento:
*   Define `os.environ["ENVIRONMENT"] = "test"`.
*   Define `os.environ["DATABASE_URL"] = "sqlite:///:memory:"`.
*   Invoca `init_db()` antes da execução dos testes e garante teardown limpo.
*   Desta forma, os testes unitários de regras de negócio da CLT e cálculos de apuração mensal executam de forma autocontida e instantânea.


--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Manter Fallback Silencioso para SQLite em Falha de Conexão

*   **Pros**: 
    *   Permite que a aplicação inicie mesmo se o Docker ou PostgreSQL estiverem indisponíveis na máquina do desenvolvedor.
    *   Zero atrito inicial para quem não tem Docker instalado localmente.
*   **Cons**:
    *   Mascara problemas reais de conexão de banco de dados em produção e homologação.
    *   Cria divisão oculta do livro contábil (*split-brain ledger*), gravando marcações em arquivos SQLite isolados.
    *   Quebra a unicidade e continuidade do NSR e o encadeamento de hashes SHA-256 exigidos pela Portaria MTP nº 671/2021.
    *   Gera falso sentimento de estabilidade para os operadores do sistema.
*   **Reason for Rejection**: Rejected by author: O risco de quebra de compliance fiscal trabalhista da Portaria 671 e a perda de rastreabilidade de ponto tornam inadmissível qualquer fallback silencioso em ambiente de aplicação ativa. A aplicação deve ser estritamente *fail-fast*.

### Alternative B: Implementar Framework de Migrações Declarativas (Alembic) Imediatamente

*   **Pros**:
    *   Gera histórico formal e versionado de modificações de schema (`upgrade()` e `downgrade()`).
    *   Permite alterações incrementais de colunas sem recriar o banco de dados.
*   **Cons**:
    *   Adiciona complexidade desnecessária nesta etapa (módulo `alembic/`, `alembic.ini`, dependências extras e novos comandos de CI/CD).
    *   Não há dados legados em produção que justifiquem a necessidade de migração estrutural no momento.
    *   Aumenta a curva de aprendizado inicial e o tempo de setup do time.
*   **Reason for Rejection**: Rejected by author: Princípio YAGNI (You Aren't Gonna Need It). O banco de dados subirá do zero no container Docker e as instruções DDL idempotentes em `init_db()` (`CREATE TABLE IF NOT EXISTS`) já garantem a integridade das tabelas e a carga das sementes iniciais sem introduzir overhead de migrações nesta fase.

### Alternative C: Exigir Execução de Testes Unitários Exclusivamente contra Container PostgreSQL

*   **Pros**:
    *   Garante paridade total de dialeto e execução de locks nativos (`LOCK TABLE`) em 100% dos testes.
    *   Elimina qualquer chance de discrepância sintática entre testes e produção.
*   **Cons**:
    *   Aumenta drasticamente o tempo de execução da suíte de testes (de centenas de milissegundos para vários segundos).
    *   Torna obrigatória a execução contínua do Docker na máquina do desenvolvedor durante ciclos rápidos de TDD.
    *   Aumenta a complexidade e tempo de build em esteiras de integração contínua (CI).
    *   Contraria a diretriz aprovada na ADR-001 de testes leves e ágeis.
*   **Reason for Rejection**: Rejected by author: Preservar o ciclo de feedback rápido de TDD é prioritário para a produtividade da equipe. O SQLite em memória (`sqlite:///:memory:`) atende perfeitamente à validação de regras de negócio, cálculos de jornada CLT e contratos de API, enquanto testes de concorrência e integridade de NSR do REP-P podem ser validados com o container ativo.


--------------------------------------------------------------------------------

## Non-Functional Requirements

### 1. Segurança e Gestão de Segredos
*   Nenhuma credencial ou string de conexão com senha poderá constar em código versionado.
*   O arquivo `.env` deve ser obrigatoriamente ignorado pelo Git no `.gitignore`.
*   O arquivo `.env.example` conterá exclusivamente parâmetros para ambiente local de desenvolvimento com credenciais descartáveis.

### 2. Concorrência, Latência e Dimensionamento
*   **Tempo de Retenção do Lock de NSR:** A janela de bloqueio exclusivo de tabela (`LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE`) deve ser estritamente inferior a 2 milissegundos por requisição de batida.
*   **Capacidade de Atendimento Concorrente:** O pool de conexões (`QueuePool`) com 10 conexões permanentes e até 20 conexões em overflow suportará picos de 30 requisições simultâneas sem gerar erros de esgotamento (`TimeoutError`).
*   **Detecção de Conexões Mortas:** A diretiva `pool_pre_ping=True` testará a saúde de cada conexão com `SELECT 1` antes da entrega à aplicação, prevenindo falhas de `OperationalError` causadas por reinicializações de container.

### 3. Confiabilidade e Resiliência de Infraestrutura
*   O container PostgreSQL possuirá verificação de integridade periódica com `pg_isready`.
*   O volume persistente `kairos_pgdata` garante sobrevivência dos dados fiscais entre recriações de containers (`docker compose down` e `docker compose up`).

### 4. Rollback e Desativação
*   Caso seja necessário reverter a arquitetura, a restauração da versão anterior de `backend/database.py` e remoção de `docker-compose.yml` reativa o funcionamento local sem corromper o repositório. O volume Docker `kairos_pgdata` permanece isolado e pode ser removido explicitamente com `docker volume rm kairos_pgdata`.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `docker-compose.yml` (Create)
*   **Type / Scope:** Infraestrutura de Containers Docker
*   **Proposed Changes:**
    *   Definir serviço `db` utilizando a imagem estável `postgres:16-alpine`.
    *   Atribuir nome fixo de container `kairos-postgres-16`.
    *   Configurar variáveis de ambiente com fallback para desenvolvimento: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`.
    *   Mapear porta `${POSTGRES_PORT:-5432}:5432`.
    *   Definir volume nomeado `kairos_pgdata` montado em `/var/lib/postgresql/data`.
    *   Definir healthcheck com `test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-kairos_ponto}"]`, `interval: 5s`, `timeout: 3s`, `retries: 5`.

#### 2. `.env.example` (Create)
*   **Type / Scope:** Modelo de Configuração de Ambiente
*   **Proposed Changes:**
    *   Disponibilizar template com todas as chaves obrigatórias: `ENVIRONMENT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`.
    *   Documentar instruções de cópia para `.env` no cabeçalho do arquivo.

#### 3. `.gitignore` (Modify)
*   **Type / Scope:** Governança do Repositório Git
*   **Proposed Changes:**
    *   Adicionar `.env` explicitamente à lista de arquivos ignorados para assegurar que credenciais locais de banco nunca sejam comitadas.
    *   Garantir que `.env.example` continue versionado.

#### 4. `requirements.txt` (Modify)
*   **Type / Scope:** Gerenciamento de Dependências Python
*   **Proposed Changes:**
    *   Assegurar a presença das dependências `python-dotenv>=1.0.1` e `psycopg2-binary>=2.9.9`.

#### 5. `backend/database.py` (Modify)
*   **Type / Scope:** Camada de Conexão e Abstração DB-API
*   **Proposed Changes:**
    *   Importar e executar `load_dotenv()` no topo do arquivo.
    *   Remover a constante `DEFAULT_PG_URL` e o bloco `try/except` de fallback silencioso para `sqlite:///pontos.db`.
    *   Implementar validação estrita: se `DATABASE_URL` não estiver definida e `ENVIRONMENT != "test"`, levantar `RuntimeError` informativo.
    *   Configurar a criação da engine via `QueuePool` com parâmetros `pool_size`, `max_overflow`, `pool_timeout`, `pool_recycle` e `pool_pre_ping=True` quando `IS_POSTGRES` for verdadeiro.
    *   Configurar `StaticPool` com `check_same_thread=False` quando `DATABASE_URL` apontar para SQLite em memória (`:memory:`).
    *   Preservar a compatibilidade da classe `SQLAlchemyCompatCursor` com a tradução de `BEGIN IMMEDIATE` para `LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE`.

#### 6. `backend/main.py` (Modify)
*   **Type / Scope:** Ponto de Entrada da API FastAPI e Ciclo de Vida
*   **Proposed Changes:**
    *   Implementar o gerenciador de ciclo de vida assíncrono `@asynccontextmanager async def lifespan(app: FastAPI)`.
    *   No startup do `lifespan`: testar a conexão ativa com o banco de dados; em caso de falha, registrar log crítico com orientação amigável (`docker compose up -d`) e abortar com `RuntimeError`; se conectou com sucesso, invocar `init_db()`.
    *   No shutdown do `lifespan`: invocar `engine.dispose()` para liberar graciosamente todas as conexões abertas no pool.
    *   Passar `lifespan=lifespan` na instanciação do `FastAPI()`.

#### 7. `reset_ambiente.py` (Modify)
*   **Type / Scope:** Utilitário de Limpeza e Reset de Banco
*   **Proposed Changes:**
    *   Carregar variáveis via `load_dotenv()`.
    *   Garantir que as operações de `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` operem contra a instância configurada em `DATABASE_URL` sem assumir paths fixos.

#### 8. `tests/conftest.py` (Create)
*   **Type / Scope:** Configuração Global da Suíte de Testes Pytest
*   **Proposed Changes:**
    *   Definir programmaticamente `os.environ["ENVIRONMENT"] = "test"` e `os.environ["DATABASE_URL"] = "sqlite:///:memory:"` antes do carregamento de qualquer módulo de persistência.
    *   Disponibilizar fixture autouse com escopo de sessão/módulo que executa `init_db()` e garante ambiente pristino para execução em menos de 0.5 segundos sem necessidade de Docker ativo.

#### 9. `docs/adr/ADR-005-postgresql-docker-infraestrutura.md` (Create)
*   **Type / Scope:** Registro Formal de Decisão de Arquitetura (ADR)
*   **Proposed Changes:**
    *   Registrar a ADR-005 formalizando a escolha do PostgreSQL 16 Alpine via Docker Compose, o princípio *fail-fast*, o dimensionamento do `QueuePool(10, 20)` para a Portaria 671 e o isolamento de SQLite em memória nos testes unitários.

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
*   **Critério de Sucesso:** A aplicação recusa iniciar, encerra a execução com código diferente de zero, exibe no terminal a mensagem amigável com a instrução `docker compose up -d` e **não** cria o arquivo `pontos.db`.

#### 3. Validação de Conectividade e Carga Inicial (Seeds)
*   **Cenário:** Container em execução (`docker compose up -d`).
*   **Comando:** Iniciar a API (`python run.py`).
*   **Critério de Sucesso:** Log emitido indicando conexão estabelecida com PostgreSQL 16, tabelas criadas e registros de empresa e administrador padrão inseridos.

#### 4. Validação de Concorrência e Lock de NSR (Portaria 671)
*   **Cenário:** Disparo de 20 requisições simultâneas de registro de ponto para o endpoint `/api/ponto/registrar`.
*   **Critério de Sucesso:** Todas as 20 batidas retornam HTTP 200, com NSRs estritamente incrementais sem repetição nem lacunas, e sem ocorrência de timeouts ou conexões presas no pool.

#### 5. Validação de Isolamento da Suíte de Testes Unitários
*   **Cenário:** Container Docker desligado (`docker compose stop db`).
*   **Comando:** Executar a suíte de testes (`pytest`).
*   **Critério de Sucesso:** 100% dos testes unitários executam e passam em menos de 1 segundo utilizando SQLite em memória (`:memory:`), sem falhas de conexão de rede.

#### 6. Validação do Script de Reset
*   **Comando:** `python reset_ambiente.py`
*   **Critério de Sucesso:** Execução do `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` com sucesso no PostgreSQL e recriação dos dados semente com IDs 1..N exatos.

--------------------------------------------------------------------------------

*Drafted with EGM*
