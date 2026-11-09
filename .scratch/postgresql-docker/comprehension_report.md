# Comprehension Test Report: Stage 6

**Target:** `docs/designs/postgresql-docker-infraestrutura.md`  
**Reviewer:** `egm-comprehension` (Naive Reader Persona)

---

### What this proposes
Este documento propõe padronizar a persistência de dados do Kairós no PostgreSQL 16 Alpine orquestrado via Docker Compose com volume persistente dedicado. A especificação elimina o mecanismo de fallback silencioso para SQLite em runtime, adotando uma política estrita de *fail-fast* onde o FastAPI aborta sua inicialização caso o banco corporativo esteja indisponível. Além disso, introduz o gerenciamento centralizado de configurações via `.env`, dimensiona o pool de conexões SQLAlchemy (`QueuePool`) para suportar concorrência com bloqueio de tabela para geração ininterrupta de NSR, move a inicialização de schema e encerramento de pool para o ciclo de vida assíncrono (`lifespan`) do FastAPI, e isola a execução da suíte de testes unitários em memória (`sqlite:///:memory:`).

### How the existing system works, per this document
De acordo com o documento, a aplicação atualmente armazena credenciais e a URL de conexão do PostgreSQL de forma hardcoded diretamente no código-fonte em `backend/database.py`. Quando a conexão com o PostgreSQL falha, um bloco de tratamento de exceção (`try/except`) mascara o erro e chaveia silenciosamente a persistência para um arquivo SQLite local (`sqlite:///pontos.db`). As rotinas de criação de schema DDL (`init_db`) e inserção de dados semente rodam no escopo global de importação de módulos Python, sem gestão formal de inicialização ou encerramento de conexões. Por fim, o projeto carece de um descritor padronizado de infraestrutura (Docker Compose), resultando em configurações manuais e divergentes entre ambientes de desenvolvimento.

---

### Findings

#### 1. [Major] - Ausência de instrução para remoção da execução de DDL/seed no escopo global
* **Affected Scope:** Seção *The Problem* (linhas 24-25) e Seção 5 do Plano Detalhado (`backend/database.py`, linhas 314-323).
* **Discrepancy Description & Rationale:** O documento identifica como problema crítico o fato de que "as rotinas de DDL e seed rodam em escopo global de importação de módulos Python" e define como meta movê-las para o `lifespan` do FastAPI. No entanto, na lista de modificações detalhadas de `backend/database.py`, não há nenhuma instrução explícita para remover a invocação global de `init_db()` ou carga de seeds no momento do import. Caso a chamada de módulo não seja removida, a aplicação tentará conectar e executar DDL no momento em que qualquer arquivo importar `backend.database` — antes mesmo do `lifespan` assumir o controle —, quebrando o princípio fail-fast estruturado e potencialmente executando o DDL em duplicidade.

#### 2. [Major] - Incompatibilidade sintática de `TRUNCATE` no suporte a SQLite em `reset_ambiente.py`
* **Affected Scope:** Meta G7 (linha 37), Seção 7 do Plano Detalhado (linhas 332-337) e Seção 6 do Plano de Verificação (linhas 378-380).
* **Discrepancy Description & Rationale:** A meta G7 estipula atualizar `reset_ambiente.py` para "operar tanto em PostgreSQL quanto em SQLite de maneira determinística". Contudo, as instruções de implementação e o critério de sucesso do teste prescrevem a execução de `TRUNCATE TABLE ... RESTART IDENTITY CASCADE`. O motor SQLite não suporta a instrução `TRUNCATE`, tampouco as cláusulas `RESTART IDENTITY CASCADE`. O documento precisa explicitar a ramificação por dialeto (uso de `DELETE FROM` e limpeza de `sqlite_sequence` para SQLite, e `TRUNCATE ... CASCADE` para PostgreSQL), sanando a contradição entre a meta prometida e a implementação especificada.

#### 3. [Major] - Ambiguidade no ciclo de injeção de variáveis de ambiente para testes (`conftest.py`)
* **Affected Scope:** CUJ 4 (linhas 66-70), Seção 7 da Arquitetura (linhas 213-220) e Seção 8 do Plano Detalhado (linhas 338-343).
* **Discrepancy Description & Rationale:** O documento afirma repetidamente que uma "fixture global do pytest configura DATABASE_URL=sqlite:///:memory:". No ciclo de execução do `pytest`, fixtures (mesmo com `autouse=True`) são executadas após a fase de coleta (*collection phase*), momento em que os módulos de teste e seus imports já foram carregados pelo interpretador. Se os testes importarem `backend.main` ou `backend.database` no topo do arquivo, o motor SQLAlchemy já terá sido instanciado lendo o `.env` de desenvolvimento antes da fixture rodar. O plano precisa explicitar que a atribuição de `os.environ["DATABASE_URL"]` e `os.environ["ENVIRONMENT"]` deve ocorrer no nível raiz (*top-level*) do `conftest.py` antes de qualquer import de aplicação.

#### 4. [Nit] - Redundância e risco de dessincronização de parâmetros no `.env`
* **Affected Scope:** Seção 3 da Arquitetura (linhas 121-141) e Seções 1 e 2 do Plano Detalhado (linhas 287-302).
* **Discrepancy Description & Rationale:** O template `.env.example` fornece tanto as variáveis decompostas (`POSTGRES_USER`, `POSTGRES_PORT`, etc.) quanto a string consolidada `DATABASE_URL`. O Docker Compose consome exclusivamente as variáveis decompostas, enquanto o código Python consome diretamente `DATABASE_URL`. O documento deve esclarecer a relação de precedência (ex.: compor dinamicamente a URL caso não fornecida explicitamente).

#### 5. [Nit] - Conceito/função não definida: `iniciar_transacao_nsr()`
* **Affected Scope:** CUJ 3 (linha 63).
* **Discrepancy Description & Rationale:** O CUJ 3 afirma que cada requisição obtém uma conexão do pool e invoca `iniciar_transacao_nsr()`. Essa função deve ser explicitamente identificada como método existente em `backend/repositories/sql_repositories.py` (`SqlRepPRepository`).

#### 6. [Nit] - Referência opaca a documento interno: `ADR-001`
* **Affected Scope:** Seção *Alternatives Considered*, Alternativa C (linha 257).
* **Discrepancy Description & Rationale:** O texto rejeita a alternativa C citando "ADR-001 de testes leves e ágeis" sem link de arquivo (`docs/adr/ADR-001-stack-tecnologica.md`) ou breve síntese do conteúdo.

#### 7. [Nit] - Ausência de comando acionável para o teste de concorrência
* **Affected Scope:** Seção 4 do Plano de Verificação (linhas 369-372).
* **Discrepancy Description & Rationale:** Falta especificar a linha de comando ou script executável esperado para gerar os 20 disparos simultâneos de teste (ex.: `python tools/test_concorrencia_nsr.py` ou comando pytest parametrizado).

#### 8. [Nit] - Mensagem de erro fail-fast com host e porta hardcoded
* **Affected Scope:** Seção 4 da Arquitetura (linhas 148-152).
* **Discrepancy Description & Rationale:** A mensagem de erro fatal especificada traz fixos os valores `localhost:5432`. Deve interpolar os valores reais configurados nas variáveis de ambiente.
