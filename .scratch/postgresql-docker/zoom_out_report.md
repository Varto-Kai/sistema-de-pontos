# Goldfish Review Report: Stage 5 (Initial Zoom Out Review)

**Target:** `docs/designs/postgresql-docker-infraestrutura.md` (Lines 1-384)  
**Standard:** `resources/document_standards/zoom-out-standard.md` & Inventive Contradiction Framework

## Reviewer Status

| Reviewer | Status |
| :--- | :--- |
| `egm-zoom-out` (Skeptical Architect) | Completed |
| `egm-inventive-catalyst` (Inventive Catalyst) | Completed |

---

## Executive Summary

A proposta ataca diretamente a causa raiz da fragilidade de persistência do Kairós: **eliminar o fallback silencioso para SQLite**, prevenindo o risco de *split-brain ledger* e corrupção da cadeia contábil/fiscal de NSR da Portaria MTP nº 671/2021.

Contudo, a auditoria revelou uma desconexão técnica crítica (**Blocker**) entre a estratégia de testes proposta e a implementação real de `get_connection()`, além de oportunidades de simplificação arquitetural (remoção de variáveis redundantes no `.env`, desduplicação do fail-fast e mitigação de contenção no lock de NSR).

---

## Prioritized Findings

### 1. [Blocker] Desconexão Arquitetural entre `StaticPool` em Memória e `get_connection()`
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Seção 5 (linhas 170-173), Seção 7 (linhas 213-220) e Item 5 do Plano de Implementação (linhas 314-323).
* **Discrepancy Description:** O documento especifica configurar a engine do SQLAlchemy com `poolclass=StaticPool` e `DATABASE_URL=sqlite:///:memory:` para a suíte de testes unitários (G6 e CUJ 4). Contudo, no código atual de `backend/database.py` (linhas 157-168), a função `get_connection()` ignora a engine quando o dialeto é SQLite e chama diretamente `sqlite3.connect(DB_PATH)`.
* **Rationale & Recommendation:** Se `DATABASE_URL=sqlite:///:memory:` for injetada no teste, `get_connection()` continuará gravando no arquivo em disco `pontos.db`. A engine com `StaticPool` torna-se código morto e os testes falharão em ser verdadeiramente voláteis e em memória. O design deve explicitar que `get_connection()` obterá conexões através de `engine.raw_connection()` para ambos os dialetos (ou derivar o path do SQLite da URL configurada), eliminando a amarração estática a `DB_PATH`.

### 2. [Major] Saturação do Pool de Conexões por Contenção de Lock de Tabela de NSR
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Seção 5 (*Camada de Conexão e Dimensionamento de Pool*) e Seção 6 (*Mecânica de Serialização de NSR*).
* **Discrepancy Description:** O design aceita que a concorrência de NSR seja tratada inflando o pool para 30 conexões (`QueuePool(10, 20)`) sob `LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE`. Em surtos de marcações simultâneas, até 30 conexões são retiradas do pool, mas todas exceto uma ficam enfileiradas esperando a liberação do lock de tabela. Isso esgota o pool da aplicação e causa *head-of-line blocking*, gerando `TimeoutError` em endpoints de leitura, autenticação e painel gerencial.
* **Rationale & Recommendation:** Aplicar o padrão **Intermediary (Padrão 8)** ou **Segmentation (Padrão 1)**:
  - Intermediary: Sincronizar a etapa crítica de alocação de NSR na aplicação antes de retirar a conexão do pool, de modo que apenas 1 requisição por vez aloque conexão para o lock (< 2 ms), preservando as demais conexões para leituras e autenticação.
  - Segmentation: Segmentar o lock para uma linha de controle dedicada (ex.: `SELECT ultimo_nsr FROM nsr_sequencia FOR UPDATE`) em vez de travar a tabela inteira `marcacoes`.

### 3. [Major] Sobre-parametrização e Risco de Desincronização no `.env` (YAGNI / Duplicidade)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Seção 3 (linhas 121-141) e Item 2 do Plano de Implementação (linhas 297-302).
* **Discrepancy Description:** O design define simultaneamente variáveis atômicas (`POSTGRES_USER`, `POSTGRES_PORT`, etc.) e `DATABASE_URL`, além de 4 knobs de configuração interna de pool (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`).
* **Rationale & Recommendation:** Se um desenvolvedor alterar `POSTGRES_PORT=5433` no `.env` para evitar conflito local de porta, o container Docker subirá na porta 5433, mas a aplicação tentará conectar na 5432 (hardcoded em `DATABASE_URL`), quebrando a inicialização. Além disso, expor 4 variáveis para parâmetros de pool é sobre-engenharia desnecessária para o monólito local. Recomenda-se fixar os parâmetros do pool como constantes sensatas em `database.py` e compor a `DATABASE_URL` dinamicamente a partir das variáveis individuais ou mantê-la como fonte única.

### 4. [Major] Duplicação de Responsabilidade na Validação Fail-Fast (DRY)
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Seção 4 (linhas 143-158) e Itens 5 e 6 do Plano de Implementação (linhas 314-331).
* **Discrepancy Description:** O documento propõe checar e validar a conectividade em dois pontos: no carregamento/import de `database.py` e novamente no `lifespan` de `main.py` antes de chamar `init_db()`.
* **Rationale & Recommendation:** Redundância desnecessária. O `init_db()` executado no `lifespan` é o ponto natural de validação: basta não silenciar exceções de conexão e formatar o erro com a instrução `docker compose up -d`.

### 5. [Major] Conflito Conceitual: `QueuePool` vs. Retenção de Lock de Tabela
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Meta G4 (linha 34), Seção 6 (linhas 183-187) e CUJ 3 (linhas 61-65).
* **Discrepancy Description:** O texto associa o tamanho do pool à liberação imediata do lock de tabela.
* **Rationale & Recommendation:** O tamanho do pool não tem relação com o tempo de retenção de locks em nível de tabela no PostgreSQL (que persistem até o `COMMIT`/`ROLLBACK`). Desacoplar a justificativa do pool da mecânica do lock de NSR.

### 6. [Nit] Fragilidade de Inicialização sem Janela de Amortecimento / Retry
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Seção 4 (linhas 148-154) e Item 6 do Plano de Implementação.
* **Discrepancy Description:** Em fluxos onde o desenvolvedor roda `docker compose up -d && python run.py`, o container leva de 1 a 3 segundos para abrir o socket 5432, causando aborto falso-positivo imediato.
* **Rationale & Recommendation:** Aplicar o padrão **Beforehand Cushioning (Padrão 4)**: conceder uma janela curta de tolerância (ex.: 3 a 5 tentativas com backoff de 1s) antes de disparar o erro fatal.

### 7. [Nit] Acoplamento de DDL e Sementes ao Lifespan dos Web Workers HTTP
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** Seção 4 e Meta G5.
* **Discrepancy Description:** Se a aplicação rodar com múltiplos workers (`uvicorn --workers 4`), múltiplos processos executam `init_db()` concorrentemente no startup.
* **Rationale & Recommendation:** Documentar a execução de `init_db()` como idempotente (`CREATE TABLE IF NOT EXISTS` com tratamento de conflito em seeds) ou considerar comando dedicado de bootstrap em deploys com múltiplos workers.

### 8. [Nit] Saneamento de Referências Cosméticas a "PostgreSQL 18"
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Comentários e docstrings em `backend/database.py`, `reset_ambiente.py` e `ADR-001`.
* **Discrepancy Description:** O código contém referências históricas à versão fictícia "PostgreSQL 18".
* **Rationale & Recommendation:** Saneamento pontual nos comentários e docstrings para alinhar com "PostgreSQL 16".

---

*Relatório consolidado pelo Elephant a partir das revisões especializadas de Stage 5.*
