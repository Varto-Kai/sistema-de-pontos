# Critic Review Report: Stage 7

**Target:** `docs/designs/postgresql-docker-infraestrutura.md` (Lines 1-282, `FeatureRange`)  
**Standard:** `resources/document_standards/feature-spec-standard.md`  
**Reviewers:** `egm-design` (Design Critic), `egm-structural` (Structural Validator), `egm-style` (Copy Editor)

---

## Reviewer Status

| Reviewer | Status |
| :--- | :--- |
| `egm-design` (Design Critic) | Completed |
| `egm-structural` (Structural Validator) | Completed |
| `egm-style` (Copy Editor) | Completed |

---

## Executive Summary

A auditoria antagônica do escopo de especificação (`FeatureRange`) confirmou a necessidade e validade da transição para PostgreSQL 16 via Docker Compose com encerramento do fallback silencioso. Contudo, foram levantados **4 Blockers arquiteturais**, **7 apontamentos Major** e diversos **Nits estruturais e editoriais** que precisam ser tratados para garantir estabilidade operacional sob concorrência e conformidade regulatória.

---

## Prioritized Findings

### 🔴 Blockers

#### 1. [Blocker] Esgotamento do Pool por Contenção de Lock Exclusivo de Tabela (`LOCK TABLE marcacoes`)
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 34 (G4), 61-65 (CUJ 3), 174-211 (Seção 6), 269-272 (NFR 2).
* **Discrepancy Description:** 
  1. A premissa de latência "< 2 ms" sob `LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE` ignora o `fsync` do WAL do PostgreSQL em disco virtualizado no Docker/Windows (latência real de 5ms a 15ms).
  2. O cálculo de hash SHA-256 no domínio (`rep_p.py`) depende de `novo_nsr` e `hash_anterior`, ocorrendo obrigatoriamente *dentro* da janela de lock.
  3. Como a transação retira conexão do pool no início da requisição, sob rajadas de ponto (ex.: centenas de colaboradores às 08:00), 1 requisição retém o lock enquanto até 29 conexões ficam enfileiradas esperando no Postgres. A 31ª requisição sofre `TimeoutError`, violando a **coleta livre e irrestrita da Portaria 671** (`AGENTS.md` Seção 4).
* **Rationale & Recommendation:** Substituir o bloqueio amplo da tabela por uma tabela de controle de sequência atômica de linha única com row-level lock (`SELECT proximo_nsr FROM controle_nsr WHERE id = 1 FOR UPDATE`) ou lock consultivo (`pg_advisory_xact_lock(1)`). Requisitar a conexão de persistência estritamente no momento da gravação (*just-in-time*) e definir `lock_timeout='3s'`.

#### 2. [Blocker] Inexistência de Context Manager / Bloco `finally` de Rollback no Código Atual
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 186-187 (Seção 6).
* **Discrepancy Description:** O documento afirma que "o bloco `finally` garante a execução imediata de `rollback()` e fechamento da conexão DB-API". Contudo, em `backend/domains/rep_p.py` (L264-310), não existe nenhum bloco `try...finally` envolvendo `repo.iniciar_transacao_nsr()`, `repo.inserir_marcacao()` e `repo.confirmar_transacao()`. Em caso de erro de persistência, a transação permanece aberta no Postgres, retendo o lock exclusivo e travando todas as marcações subsequentes do estabelecimento.
* **Rationale & Recommendation:** Exigir formalmente no design um context manager de transação (`with repo.transacao_nsr(): ...`) que execute `conn.rollback()` incondicionalmente no bloco `finally`, associado a dependências do FastAPI baseadas em `yield`.

#### 3. [Blocker] Plano de Rollback Indutor de Perda Crítica de Dados Fiscais
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 278-280 (NFR 4 - Rollback e Desativação).
* **Discrepancy Description:** O documento descreve que, em caso de rollback, basta reverter o código e desativar o Docker Compose para voltar a usar `sqlite:///pontos.db`. Se isso ocorrer após a aplicação operar em PostgreSQL, todas as marcações e NSRs gravados no Postgres serão abandonados, e o SQLite continuará gravando de um estado defasado, gerando lacunas de NSR, duplicidades e quebra da integridade contábil fiscal.
* **Rationale & Recommendation:** O plano de rollback deve declarar explicitamente o ponto de não-retorno (*point of no return*) após corte para produção ou definir procedimento de exportação reversa (*dump*) dos dados do PostgreSQL para o SQLite legado antes de qualquer reversão emergencial.

#### 4. [Blocker] Condição de Corrida no DDL/Seed do `lifespan` sob Múltiplos Workers Uvicorn
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 35 (G5) e 147-153 (Seção 4).
* **Discrepancy Description:** Em ambientes com múltiplos workers Uvicorn (`uvicorn --workers N`), todos os processos disparam o evento `lifespan` simultaneamente. As rotinas de seed em `backend/database.py` checam `if count == 0` antes de inserir. Múltiplos workers avaliando `count == 0` em paralelo disparam inserções duplicadas, gerando erros fatais de chave única (`UNIQUE constraint failed`) e derrubando os workers no boot.
* **Rationale & Recommendation:** Proteger a execução de `init_db()` com lock consultivo distribuído (`pg_advisory_xact_lock(19842026)`) durante o startup ou isolar o provisionamento de schema em etapa dedicada de pré-inicialização.

---

### 🟡 Major Findings

#### 5. [Major] Seção `Open Questions` Posicionada Fora de Ordem
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Linhas 45-48.
* **Discrepancy Description:** `## Open Questions` foi colocada imediatamente após `## Non-Goals` e antes de `## Critical User Journeys` e da Arquitetura. Em padrões canônicos, questões abertas pertencem ao final do documento, após a arquitetura e alternativas. Declarar que não há questões abertas antes de apresentar o design quebra a ordem lógica de leitura.
* **Recommendation:** Mover `## Open Questions` para após as NFRs ou antes de Detailed Implementation.

#### 6. [Major] Ausência de Seção Mandatória: `Risks & Mitigations`
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Após NFRs (linha 281).
* **Discrepancy Description:** O documento não possui uma seção formal `## Risks & Mitigations` detalhando os riscos de saturação de pool, contenção de locks, perda de dados em rollback e falhas de container.
* **Recommendation:** Criar a seção dedicada `## Risks & Mitigations` consolidando os riscos identificados na auditoria.

#### 7. [Major] Falta do Pilar de Observabilidade e Telemetria em NFRs
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Linhas 262-280.
* **Discrepancy Description:** Falta estabelecer critérios não-funcionais para telemetria de pool (latência de checkout, taxa de overflow, métricas de healthcheck e logs de queries lentas).
* **Recommendation:** Adicionar `### 5. Observabilidade e Telemetria` em NFRs.

#### 8. [Major] Classificação Incorreta de Procedimento Operacional sob NFRs
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Linhas 278-280 (`### 4. Rollback e Desativação`).
* **Discrepancy Description:** Procedimentos operacionais de rollback e contingência não são atributos de qualidade de software (ISO 25010), pertencendo à seção de Riscos e Operação.
* **Recommendation:** Realocar para `Risks & Mitigations`.

#### 9. [Major] Testes Unitários 100% em SQLite Criam Ponto Cego das Expressões Regulares de Tradução SQL
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 36 (G6), 213-221 (Seção 7), 248-259 (Alternative C).
* **Discrepancy Description:** Como a suíte unitária roda exclusivamente em SQLite, dezenas de linhas de tradução regex em `SQLAlchemyCompatCursor` (`_translate_sql`: `?` -> `%s`, `RETURNING id`, `ON CONFLICT DO NOTHING`) nunca são exercitadas no CI.
* **Recommendation:** Adicionar teste de integração contratual básico rodando contra PostgreSQL no CI.

#### 10. [Major] Esgotamento do Limite Padrão de Conexões do PostgreSQL (`max_connections=100`)
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Linhas 34 (G4), 163-169 (Seção 5).
* **Discrepancy Description:** Com 4 workers Uvicorn e `pool_size=10, max_overflow=20`, a demanda teórica atinge 120 conexões, estourando o teto nativo de 100 conexões do PostgreSQL (`FATAL: sorry, too many clients already`).
* **Recommendation:** Configurar explicitamente `max_connections=200` no `docker-compose.yml` ou calibrar o pool por worker para `pool_size=5, max_overflow=10`.

#### 11. [Major] Atribuição Regulatória Indevida à Portaria 671 para Parâmetros de Pool
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** Linha 136 (`# Parâmetros de Dimensionamento do Pool (Portaria 671)`) e Linha 34 (Meta G4).
* **Discrepancy Description:** A Portaria 671 veda bloqueio de ponto e impõe NSR contínuo; ela não define parâmetros de infraestrutura de software como tamanhos de pool SQLAlchemy. A redação atual associa erroneamente a liberação de lock de tabela à configuração do `QueuePool`.
* **Recommendation:** Calibrar a redação para "Dimensionamento de Pool para Concorrência de Batidas" e explicitar que a liberação de lock decorre do `COMMIT`/`ROLLBACK` da transação atômica.

---

### 🟢 Nits Relevantes

12. **Configurações Ausentes no Compose (`egm-design`)**: Adicionar `shm_size: 256mb` e `TZ: America/Sao_Paulo` ao container.
13. **Metadados do Cabeçalho (`egm-structural`)**: Adicionar `Reviewers` e referência à issue do GitHub (`Issue: #XX`).
14. **Terminologia de Seção (`egm-structural`)**: Renomear `## Technical Plan (Architecture)` para `## Architecture & System Design`.
15. **Remoção de Residual de Boilerplate (`egm-structural`)**: Limpar repetições `* **Reason for Rejection**: Rejected by author:`.
16. **Links de Arquivos (`egm-structural`)**: Substituir caminhos em código puro por links markdown relativos clicáveis.
17. **Saneamento de Hipérboles Editoriais (`egm-style`)**: Remover termos como "corporativo", "estrita", "definitiva", "drasticamente", "instantânea" e "conexões zumbis".

---

*Relatório consolidado pelo Elephant a partir das revisões especializadas de Stage 7.*
