# Goldfish Annotated Review Report

**Status:** resolved  
**Target:** `docs/designs/postgresql-docker-infraestrutura.md` (Lines 1-282, `FeatureRange`)

## Prioritized Findings & AI Suggestions

### 1. Esgotamento do Pool por Contenção de Lock Exclusivo de Tabela [`egm-design`] - Severity: Blocker
*   **Affected Scope:** [Lines 34, 61-65, 174-211, 269-272](docs/designs/postgresql-docker-infraestrutura.md#L34-L272) (Goals G4, CUJ 3, Seção 6, NFR 2)
*   **Discrepancy Description:** `LOCK TABLE marcacoes IN SHARE ROW EXCLUSIVE MODE` causa serialização de tabela inteira no PostgreSQL. Sob rajadas de ponto simultâneas, conexões ficam bloqueadas esperando o lock e esgotam o `QueuePool(10, 20)`, disparando `TimeoutError` (HTTP 500) na 31ª requisição e violando a coleta irrestrita da Portaria 671.
*   **Rationale:** O cálculo do hash SHA-256 depende de `novo_nsr` e `hash_anterior`, ocorrendo dentro da janela de lock, e o `fsync` do disco virtualizado sob Docker/Windows leva de 5 a 15 ms.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** A proposta deve substituir o lock amplo de tabela por um lock atômico em linha de controle de sequência (`SELECT proximo_nsr FROM controle_nsr WHERE id = 1 FOR UPDATE`) ou lock consultivo (`pg_advisory_xact_lock`), alocando a conexão de escrita no modelo *just-in-time* e configurando `lock_timeout='3s'`.
*   ***Proposed Edit:***
    *   Location: Seção 6 e NFR 2
    *   Change: Atualizar o mecanismo de serialização para lock atômico de linha e aquisição just-in-time de conexão.

### 2. Inexistência de Context Manager / Bloco `finally` de Rollback no Código Atual [`egm-design`] - Severity: Blocker
*   **Affected Scope:** [Lines 186-187](docs/designs/postgresql-docker-infraestrutura.md#L186-L187) (Seção 6)
*   **Discrepancy Description:** O documento afirma que o bloco `finally` garante rollback imediato, mas `backend/domains/rep_p.py` não possui `try...finally` envolvendo `iniciar_transacao_nsr()` e `inserir_marcacao()`. Em caso de erro, a transação fica aberta com lock retido no pool.
*   **Rationale:** Falhas de persistência deixam conexões zumbis retendo locks exclusivos no PostgreSQL.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** O documento deve prescrever a criação de um context manager formal `with repo.transacao_nsr():` com `conn.rollback()` incondicional no `finally` e injeção com `yield` no FastAPI.
*   ***Proposed Edit:***
    *   Location: Seção 6
    *   Change: Especificar o context manager `with repo.transacao_nsr():` com rollback garantido em `finally`.

### 3. Plano de Rollback Indutor de Perda Crítica de Dados Fiscais [`egm-design`] - Severity: Blocker
*   **Affected Scope:** [Lines 278-280](docs/designs/postgresql-docker-infraestrutura.md#L278-L280) (NFR 4 - Rollback e Desativação)
*   **Discrepancy Description:** Reverter o código para SQLite após a operação em PostgreSQL abandona marcações gravadas no Postgres e reinicia o SQLite de um estado defasado, gerando lacunas e duplicidades fiscais.
*   **Rationale:** Violação direta da integridade contábil do REP-P (Portaria 671).
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Declarar formalmente o *point of no return* após corte para produção e descrever runbook de exportação reversa (*dump/sync*) caso haja necessidade extrema de contingência.
*   ***Proposed Edit:***
    *   Location: Realocar para `Risks & Mitigations`
    *   Change: Documentar ponto de não-retorno e procedimento de exportação reversa antes de qualquer corte para contingência.

### 4. Condição de Corrida no DDL/Seed do `lifespan` sob Múltiplos Workers Uvicorn [`egm-design`] - Severity: Blocker
*   **Affected Scope:** [Lines 35, 147-153](docs/designs/postgresql-docker-infraestrutura.md#L35-L153) (G5, Seção 4)
*   **Discrepancy Description:** Múltiplos workers executando `init_db()` no `lifespan` em paralelo disparam inserções simultâneas em tabelas vazias, gerando erros de chave única (`UNIQUE constraint failed`) e derrubando workers no boot.
*   **Rationale:** Em concorrência, `count == 0` avaliado ao mesmo tempo por dois workers causa conflito de inserção.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Proteger a execução de `init_db()` com lock consultivo transacional no Postgres (`pg_advisory_xact_lock(19842026)`) durante o startup.
*   ***Proposed Edit:***
    *   Location: Seção 4 (Lifespan)
    *   Change: Adicionar lock consultivo (`pg_advisory_xact_lock`) envolvendo a verificação e criação de schema/seeds.

### 5. Seção `Open Questions` Posicionada Fora de Ordem [`egm-structural`] - Severity: Major
*   **Affected Scope:** [Lines 45-48](docs/designs/postgresql-docker-infraestrutura.md#L45-L48)
*   **Discrepancy Description:** `## Open Questions` está posicionada antes de CUJs e Arquitetura, quebrando a ordem lógica canônica de leitura.
*   **Rationale:** Questões abertas devem figurar após a apresentação da arquitetura e das alternativas.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Mover `## Open Questions` para após as NFRs e Riscos, imediatamente antes de Detailed Implementation.
*   ***Proposed Edit:***
    *   Location: Linhas 45-48
    *   Change: Realocar a seção para o final do escopo de arquitetura.

### 6. Ausência de Seção Mandatória: `Risks & Mitigations` [`egm-structural`] - Severity: Major
*   **Affected Scope:** [Global Scope](docs/designs/postgresql-docker-infraestrutura.md#L281)
*   **Discrepancy Description:** Falta uma seção estruturada formal `## Risks & Mitigations` para transições de banco de missão crítica.
*   **Rationale:** Transições de persistência fiscal exigem mapeamento explícito de riscos e planos de contingência.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Criar a seção `## Risks & Mitigations` cobrindo contenção de pool, perda de dados em reversão, falhas de container e clock skew.
*   ***Proposed Edit:***
    *   Location: Nova seção após NFRs
    *   Change: Inserir `## Risks & Mitigations` detalhada.

### 7. Falta do Pilar de Observabilidade e Telemetria em NFRs [`egm-structural`] - Severity: Major
*   **Affected Scope:** [Lines 262-280](docs/designs/postgresql-docker-infraestrutura.md#L262-L280) (NFR)
*   **Discrepancy Description:** Ausência de requisitos não-funcionais para monitoramento de pool, latência de checkout de conexões e logs de queries lentas.
*   **Rationale:** Operadores precisam de telemetria para prevenir incidentes em produção.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Adicionar `### 5. Observabilidade e Telemetria` com métricas do QueuePool e logs estruturados de conexão.
*   ***Proposed Edit:***
    *   Location: Seção NFR
    *   Change: Adicionar item de Observabilidade e Telemetria.

### 8. Classificação Incorreta de Procedimento Operacional sob NFRs [`egm-structural`] - Severity: Major
*   **Affected Scope:** [Lines 278-280](docs/designs/postgresql-docker-infraestrutura.md#L278-L280)
*   **Discrepancy Description:** Rollback e desativação são runbooks operacionais, não atributos de qualidade ISO 25010.
*   **Rationale:** Inconsistência de taxonomia de engenharia de software.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Mover o conteúdo de Rollback e Desativação para a nova seção `## Risks & Mitigations`.
*   ***Proposed Edit:***
    *   Location: Linhas 278-280
    *   Change: Remover de NFRs e realocar em `Risks & Mitigations`.

### 9. Testes Unitários 100% em SQLite Criam Ponto Cego de Tradução SQL [`egm-design`] - Severity: Major
*   **Affected Scope:** [Lines 36, 213-221, 248-259](docs/designs/postgresql-docker-infraestrutura.md#L36-L259)
*   **Discrepancy Description:** As expressões regulares de tradução SQL do `SQLAlchemyCompatCursor` (`?` -> `%s`, `RETURNING id`, `ON CONFLICT DO NOTHING`) nunca rodam no CI se os testes forem 100% SQLite.
*   **Rationale:** Risco de regressão silenciosa em produção no Postgres enquanto a suíte de testes passa em verde.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Especificar a criação de testes de integração contratual dedicados a executar contra PostgreSQL no pipeline de CI.
*   ***Proposed Edit:***
    *   Location: Seção 7 (Testes) e Goals G6
    *   Change: Especificar testes contratuais de integração rodando contra o container PostgreSQL no CI.

### 10. Esgotamento do Limite Padrão de Conexões do PostgreSQL (`max_connections=100`) [`egm-design`] - Severity: Major
*   **Affected Scope:** [Lines 34, 163-169](docs/designs/postgresql-docker-infraestrutura.md#L34-L169)
*   **Discrepancy Description:** 4 workers Uvicorn com pool de 30 conexões podem demandar até 120 conexões, estourando o teto nativo de 100 do PostgreSQL.
*   **Rationale:** `FATAL: sorry, too many clients already` sob picos de tráfego.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Configurar `max_connections=200` e `shared_buffers=256MB` no `docker-compose.yml` e calibrar o pool por worker para `pool_size=5, max_overflow=10`.
*   ***Proposed Edit:***
    *   Location: Seção 2 e Seção 5
    *   Change: Configurar parâmetros do servidor Postgres no Compose e calibrar pool para 5 base + 10 overflow.

### 11. Atribuição Regulatória Indevida à Portaria 671 para Parâmetros de Pool [`egm-style`] - Severity: Major
*   **Affected Scope:** [Line 136](docs/designs/postgresql-docker-infraestrutura.md#L136)
*   **Discrepancy Description:** Citar a Portaria 671 como razão para as variáveis `DB_POOL_SIZE` e `DB_MAX_OVERFLOW`.
*   **Rationale:** A Portaria 671 trata de regras trabalhistas de marcação e NSR, não de sockets de banco de dados.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Calibrar para "Dimensionamento de Pool para Concorrência de Batidas HTTP".
*   ***Proposed Edit:***
    *   Location: Linha 136
    *   Change: Atualizar o comentário do bloco de pool.

### 12. Melhorias Editoriais e de Formatação [`egm-style` / `egm-structural`] - Severity: Nit
*   **Affected Scope:** Diversos pontos (linhas 11, 13, 19, 25, 42, 73, 235, 246, 258)
*   **Discrepancy Description:** Uso de termos vagos ("corporativo"), jargão informal ("conexões zumbis"), adjetivação hiperbólica ("estrita", "definitiva"), placeholders residuais em Alternatives (`Rejected by author:` duplicado) e caminhos de arquivo sem links markdown relativos.
*   ***AI Suggestion:*** PROPOSE FIX
*   ***Justification:*** Aplicar polimento de estilo sóbrio de engenharia e hyperlinks clicáveis conforme `AGENTS.md`.
*   ***Proposed Edit:***
    *   Location: Linhas indicadas
    *   Change: Aplicar substituições editoriais pontuais.

---

*Status: Pronto para deliberação e aplicação de correções.*
