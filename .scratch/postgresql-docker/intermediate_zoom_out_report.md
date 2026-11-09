# Intermediate Zoom Out Review Report: Stage 8

**Target:** `docs/designs/postgresql-docker-infraestrutura.md` (Lines 1-459)  
**Standard:** `resources/document_standards/zoom-out-standard.md`  
**Reviewer:** `egm-zoom-out` (Skeptical Architect)

---

## Executive Summary

A revisão intermediária de Zoom Out avaliou as mitigações introduzidas nos estágios de Compreensão (Stage 6) e Crítica (Stage 7). O design consolidou com precisão o provisionamento de infraestrutura, a política de fail-fast e a proteção contra condições de corrida no boot do `lifespan`.

Contudo, a solução proposta para concorrência de NSR através da criação de uma nova tabela `controle_nsr` com `FOR UPDATE` revelou-se superdimensionada (**YAGNI**) e introduziu incompatibilidades técnicas críticas (**Blockers**):
1. **Quebra da Cadeia de Hash SHA-256 (Portaria 671):** A tabela proposta guarda apenas o número sequencial, mas cada registro Tipo 7 exige o hash SHA-256 do registro anterior. Manter uma tabela separada exigiria dual-write sync ou consulta adicional em `marcacoes`.
2. **Incompatibilidade com SQLite nos Testes:** `FOR UPDATE` é sintaxe inválida no SQLite (`near "FOR": syntax error`), quebrando a suíte de testes unitários em memória.
3. **Solução Nativa Recomendada:** O PostgreSQL já dispõe de locks consultivos transacionais (`pg_advisory_xact_lock`). Basta ajustar a camada existente de tradução SQL (`_translate_sql` em `backend/database.py`) para converter `BEGIN IMMEDIATE` em `SELECT pg_advisory_xact_lock(1001)` quando em PostgreSQL, e manter `BEGIN IMMEDIATE` quando em SQLite.

---

## Prioritized Findings

### 🔴 Blockers

#### 1. Incompatibilidade com SQLite e Quebra da Cadeia Criptográfica na Tabela `controle_nsr`
* **Affected Scope:** Seção 4 (G4), Seção 6 (linhas 200-246) e Target Files (linha 380).
* **Discrepancy Description:**
  - A Portaria 671 (Art. 74/80) e a regra de negócio do Kairós exigem simultaneamente o `novo_nsr` e o `hash_anterior` do registro antecedente. Armazenar apenas o número em `controle_nsr` força a transação a continuar consultando `marcacoes`, gerando risco de inconsistência.
  - O comando `FOR UPDATE` não existe no SQLite, quebrando a execução dos testes unitários em memória.
* **Recommendation:** Descartar a criação da tabela `controle_nsr`. Utilizar o lock consultivo transacional nativo do PostgreSQL: traduzir `"BEGIN IMMEDIATE"` para `"SELECT pg_advisory_xact_lock(1001)"` em `_translate_sql` quando `is_postgres` for verdadeiro, mantendo `"BEGIN IMMEDIATE"` no SQLite. Isso elimina DDL novo, resolve a sintaxe no SQLite e protege o registro sem bloquear leituras em `marcacoes`.

#### 2. Omissão das Camadas de Arquitetura Limpa para o Context Manager Transacional
* **Affected Scope:** Seção 6 (linhas 213-222) e Target Files to Create/Modify (linhas 339-424).
* **Discrepancy Description:** O design prescreveu `with repo.transacao_nsr() as tx: ... tx.commit()`, mas os arquivos `backend/core/ports.py` e `backend/repositories/sql_repositories.py` sequer constam na lista de arquivos a modificar, violando os contratos de portas e Clean Architecture da ADR-003.
* **Recommendation:** Em vez de inventar um objeto intermediário `tx`, garantir o rollback e fechamento através dos métodos já existentes na interface do repositório em `backend/domains/rep_p.py`:
  ```python
  try:
      repo.iniciar_transacao_nsr()
      ...
      repo.confirmar_transacao()
  except Exception:
      repo.desfazer_transacao()
      raise
  finally:
      repo.fechar()
  ```

---

### 🟡 Major Findings

#### 3. Requisitos Não-Funcionais Especulativos e Sem Suporte no Repositório (YAGNI)
* **Affected Scope:** NFR Item 4 "Observabilidade e Telemetria" (linhas 300-305).
* **Discrepancy Description:** O documento prescreve monitoramento de sockets e interceptação de alertas de healthcheck do Docker que não possuem suporte em dependências de `requirements.txt` nem endpoints previstos.
* **Recommendation:** Expurgar telemetria especulativa em prol dos logs estruturados padrão do SQLAlchemy e do `docker compose ps`.

#### 4. Menção a Scripts Inexistentes nos Planos de Mitigação e Verificação
* **Affected Scope:** Seção Risks & Mitigations (linha 323) e Verification Plan (linha 445).
* **Discrepancy Description:** Menções a `python tools/export_pg_to_sqlite.py` e `python tools/test_concorrencia_nsr.py`. Nenhum desses scripts existe no repositório nem está previsto na seção de criação de arquivos.
* **Recommendation:** Integrar a validação de concorrência diretamente na suíte de testes `tests/integration/test_postgres_contracts.py` (usando `concurrent.futures`) e expurgar ferramentas não versionadas.

---

### 🟢 Nits Relevantes

5. **Guarda de Dialeto no Lifespan**: Garantir `if IS_POSTGRES:` antes de chamar `SELECT pg_advisory_xact_lock(19842026);` para não falhar em testes sob SQLite.
6. **Ambiguidade Normativa em G4**: Remover a bifurcação "ou/ou" e definir firmemente o uso de `pg_advisory_xact_lock` via `_translate_sql`.

---

*Status: Pronto para deliberação do usuário.*
