# Implementation Readiness Report: Stage 9

**Target:** `docs/designs/postgresql-docker-infraestrutura.md` (Lines 337-459, `DetailedRange`)  
**Standard:** `resources/document_standards/implementation-readiness-standard.md`  
**Reviewers:** `egm-implementation-readiness` (Implementation Lead), `egm-codebase-details` (Codebase Auditor), `egm-style` (Copy Editor)

---

## Reviewer Status

| Reviewer | Status |
| :--- | :--- |
| `egm-implementation-readiness` | Completed |
| `egm-codebase-details` | Completed |
| `egm-style` | Completed |

---

## Executive Summary

A auditoria de prontidão técnica contra a base de código real (`Implementation Readiness Standard` e regra do *Zero-Decision*) concluiu que o plano está próximo da prontidão final, mas apresenta **2 Blockers** estruturais de Clean Architecture, **6 Majors** de dialeto/arquivos e apontamentos de estilo que impediriam um desenvolvedor de implementar a entrega na primeira tentativa sem dúvidas ou decisões independentes.

---

## Prioritized Findings

### 🔴 Blockers

#### 1. [Blocker] Violação de Clean Architecture e Omissão das Camadas de Repositório e Portas
* **Reviewers:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** Linhas 383–389 (Item 6) e Linhas 339–424 (Target Files).
* **Discrepancy Description:**
  1. O plano prescreve que o domínio `backend/domains/rep_p.py` execute SQL (`SELECT ... FOR UPDATE`). No Kairós, o domínio é estritamente isolado de SQL e drivers DB-API, dependendo da interface `RepPRepositoryPort` (`backend/core/ports.py`), cuja implementação SQL concreta reside em `backend/repositories/sql_repositories.py`.
  2. Nem `backend/core/ports.py` nem `backend/repositories/sql_repositories.py` constam na lista de arquivos a modificar (`Target Files to Create/Modify`).
  3. Além disso, conforme identificado na auditoria Zoom Out (Stage 8), a criação de `controle_nsr` com `FOR UPDATE` quebra a sintaxe do SQLite e não supre a necessidade do `hash_anterior` exigido pela Portaria 671.
* **Actionable Guidance:**
  - Incluir explicitamente `backend/core/ports.py` e `backend/repositories/sql_repositories.py` na lista de arquivos alvo.
  - Eliminar a tabela extra `controle_nsr`. O lock atômico de NSR deve ser implementado via lock consultivo nativo do PostgreSQL (`SELECT pg_advisory_xact_lock(1001)`) na tradução de `BEGIN IMMEDIATE` em `_translate_sql` (`backend/database.py`), mantendo `BEGIN IMMEDIATE` no SQLite.
  - Em `backend/domains/rep_p.py`, implementar o encapsulamento transacional seguro utilizando os métodos de repositório já previstos na arquitetura (`try... repo.iniciar_transacao_nsr() ... repo.confirmar_transacao() except: repo.desfazer_transacao() finally: repo.fechar()`), garantindo rollback incondicional.

#### 2. [Blocker] Atribuição Invertida da Remoção de `init_db()` em Escopo de Import
* **Reviewers:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** Linha 377 (Item 5) e Linhas 390–398 (Item 7).
* **Discrepancy Description:** O item 5 prescreve remover chamadas de `init_db()` em tempo de importação em `backend/database.py` (onde ela não existe em nível global, estando sob `if __name__ == "__main__":`). A chamada global em import-time que realmente existe e deve ser eliminada está na **linha 43 de `backend/main.py`** (`init_db()`). Se a linha 43 não for removida, o Uvicorn executará o DDL na importação antes do `lifespan` e sem retry, quebrando o fail-fast.
* **Actionable Guidance:** Instruir explicitamente a remoção da linha 43 (`init_db()`) no escopo de modificações de `backend/main.py`.

---

### 🟡 Major Findings

#### 3. [Major] Script de Verificação Inexistente no Repositório
* **Reviewers:** `egm-implementation-readiness`, `egm-codebase-details`, `egm-style`
* **Affected Scope:** Linha 445 (Verification Plan, Passo 4) vs Target Files (linhas 339-424).
* **Discrepancy Description:** O teste de concorrência orienta rodar `python tools/test_concorrencia_nsr.py`, mas o arquivo não existe e não consta em `Target Files to Create/Modify`.
* **Actionable Guidance:** Integrar o teste de concorrência com requisições simultâneas diretamente na nova suíte `tests/integration/test_postgres_contracts.py` (utilizando `concurrent.futures` ou `pytest-asyncio`), eliminando a dependência de scripts fantasmas.

#### 4. [Major] Diretório Inexistente no Comando de Teste Unitário (`pytest tests/unit`)
* **Reviewers:** `egm-implementation-readiness`, `egm-codebase-details`
* **Affected Scope:** Linha 450 (Verification Plan, Passo 5).
* **Discrepancy Description:** O comando prescreve `pytest tests/unit`, mas no repositório os testes residem diretamente na raiz de `tests/`. O comando falhará com erro de diretório inexistente.
* **Actionable Guidance:** Ajustar o comando para `pytest tests -m "not integration"`.

#### 5. [Major] Instanciação de `StaticPool` para SQLite em Memória na Engine
* **Reviewers:** `egm-codebase-details`
* **Affected Scope:** Linhas 378–379 (Item 5).
* **Discrepancy Description:** O plano menciona viabilizar `StaticPool`, mas a descrição de modificações de `backend/database.py` detalha apenas a criação do `QueuePool` no PostgreSQL. Sem especificar a ramificação na criação da engine (`StaticPool` e `check_same_thread=False` para `:memory:`), conexões SQLite em memória perderão as tabelas criadas no DDL.
* **Actionable Guidance:** Especificar detalhadamente a ramificação condicional da criação da engine em `backend/database.py`.

#### 6. [Major] Guarda Condicional para Lock Consultivo no `lifespan`
* **Reviewers:** `egm-codebase-details`, `egm-implementation-readiness`
* **Affected Scope:** Linha 395 (Item 7).
* **Discrepancy Description:** `pg_advisory_xact_lock(19842026)` é função exclusiva do PostgreSQL. Em testes unitários que instanciam `TestClient(app)` em SQLite, essa chamada aborta com `no such function`.
* **Actionable Guidance:** Especificar a guarda condicional `if IS_POSTGRES:` antes de invocar o advisory lock de inicialização no `lifespan`.

---

### 🟢 Nits Relevantes

7. **Declaração de Volumes no Compose (`egm-implementation-readiness`)**: Especificar o fechamento explícito do bloco de volumes (`volumes: kairos_pgdata:`) no `docker-compose.yml`.
8. **Inclusão Redundante no `.gitignore` (`egm-codebase-details`)**: O arquivo `.gitignore` já possui `.env` na linha 6; remover a instrução redundante.
9. **Dependência Já Existente (`egm-codebase-details`)**: `psycopg2-binary>=2.9.9` já consta em `requirements.txt`; focar na inclusão de `python-dotenv>=1.0.1`.
10. **Imprecisão de "Backoff Linear" (`egm-style`)**: Ajustar a redação para "tentativas de conexão com intervalo constante de 1 segundo (janela limite de 5 segundos)".
11. **Saneamento de Jargões (`egm-style`)**: Substituir "just-in-time" por "sob demanda" e "liberar graciosamente" por "encerrar conexões".

---

*Status: Relatório de prontidão técnica concluído.*
