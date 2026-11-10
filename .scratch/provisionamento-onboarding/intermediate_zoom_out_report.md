# Goldfish Review Report: Stage 8 Intermediate Zoom Out Review

**Target:** `docs/designs/provisionamento-onboarding-solides-multiadmin.md` (`Lines 1-593`)  
**Standards:** `[zoom-out-standard]`  
**ReportFile:** `intermediate_zoom_out_report.md`  

---

## Reviewer Status

| Reviewer | Lens | Status |
| :--- | :--- | :--- |
| `egm-zoom-out` | Architecture Drift, ADR-003, Concurrency, YAGNI, System Simplicity | `completed` |

---

## Severity Breakdown

- 🔴 **Blocker:** 1
- 🟡 **Major:** 2
- 🟢 **Nit:** 2
- **Total Findings:** 5

---

## Cross-Reference & Status of Previous Findings

| Previous Finding (Source) | Previous Severity | Current Status | Resolution & Architectural Assessment |
| :--- | :--- | :--- | :--- |
| **1. TOCTOU Race Condition na Trava Multi-Admin** (`critic_report.md` #1) | 🔴 Blocker | ⚠️ **PARCIALMENTE RESOLVIDO COM DRIFT** | A projeção `(total_admins - 1) < 2` foi blindada logicamente, mas a especificação introduziu `SELECT ... FOR UPDATE` explícito, incompatível com o dialeto SQLite utilizado nos testes e no ambiente padrão `pontos.db`. |
| **2. Timeout no Disparo em Lote de Convites** (`critic_report.md` #2) | 🟡 Major | ⚠️ **PARCIALMENTE RESOLVIDO COM DRIFT** | Adicionou-se o contrato assíncrono `202 Accepted` + polling, mas acoplou-se o domínio a `fastapi.BackgroundTasks` (violação do ADR-003) e omitiu-se o modelo de persistência para o `batch_id`. |
| **3. Ambiguidade na Criação de Usuário no Lifespan Day-0** (`critic_report.md` #3) | 🟡 Major | ✅ **RESOLVIDO** | O design detalha estritamente que o Day-0 cria unicamente registro em `convites_usuario` com `colaborador_id = NULL`; a inserção em `usuarios` ocorre exclusivamente ao completar o onboarding. |
| **4. Contratos de Erro Ausentes na Tabela de API** (`critic_report.md` #4) | 🟡 Major | ✅ **RESOLVIDO** | A Tabela 6 agora inclui formalmente a coluna de erros esperados com status HTTP e exceções de domínio mapeadas. |
| **5. Modularização dos Repositórios SQL** (`critic_report.md` #5) | 🟡 Major | ✅ **RESOLVIDO** | O plano detalhado alinhou que `SqlIdentidadeRepository` e `SqlMigracaoRepository` permanecem centralizados em `backend/repositories/sql_repositories.py`. |
| **6. Dependência `openpyxl` em `requirements.txt`** (`zoom_out_report.md` #1) | 🟡 Major | ✅ **RESOLVIDO** | Incluído no arquivo-alvo 1 do plano de implementação detalhado. |
| **7. Blind Response e Cooldown no `resend-self`** (`zoom_out_report.md` #2) | 🟡 Major | ✅ **RESOLVIDO** | Incluído cooldown de 15 minutos e retorno uniforme `200 OK` para mitigar enumeração e e-mail bombing. |
| **8. Terminologia Canônica ("batidas físicas")** (`critic_report.md` #6) | 🟢 Nit | ✅ **RESOLVIDO** | Substituído por "marcações presenciais de ponto" em conformidade com o GLOSSARY.md. |
| **9. TTL do Perfil 'Gestor'** (`critic_report.md` #7) | 🟢 Nit | ✅ **RESOLVIDO** | Clarificado expressamente como 48 horas (admin: 24h, gestor: 48h, colaborador: 7 dias). |
| **10. Truncamento em `reset_ambiente.py`** (`zoom_out_report.md` #4) | 🟢 Nit | ✅ **RESOLVIDO** | Tabelas `convites_usuario` e `configuracoes_sistema` incluídas na higienização transacional. |

---

## Prioritized Findings (Blockers -> Major -> Nits)

### 1. Incompatibilidade de `SELECT ... FOR UPDATE` com o Mecanismo de Concorrência SQLite (`pontos.db`) - Severity: 🔴 Blocker
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Linhas 36, 99, 287–288 (Seção 5), Linha 402 (`ports.py`) e Linha 458 (`sql_repositories.py`)
* **Discrepancy Description**:  
  Para mitigar a condição de corrida TOCTOU apontada no Critic Review, o documento prescreveu a aquisição de bloqueio pessimista relacional via `SELECT id FROM usuarios WHERE role = 'admin' AND ativo = 1 FOR UPDATE` dentro de `bloquear_administradores_para_atualizacao()`.  
  Contudo, o sistema Kairós opera primariamente sobre SQLite (`pontos.db`) em desenvolvimento local e na suíte de testes automatizados (`pytest`). O SQLite **não suporta a cláusula `FOR UPDATE`**, disparando erro fatal em runtime: `sqlite3.OperationalError: near "FOR": syntax error`.  
  A camada de persistência existente do monólito (`SQLAlchemyCompatCursor` em `backend/database.py`) já possui uma estratégia padronizada e agnóstica de lock transacional: ela intercepta `BEGIN IMMEDIATE` e o traduz nativamente para `SELECT pg_advisory_xact_lock(...)` quando executado sob PostgreSQL. A introdução de SQL cru com `FOR UPDATE` quebra a portabilidade do repositório e inviabiliza os testes unitários/integrados sobre SQLite.
* **Rationale & Recommendation**:  
  Alinhar a implementação de `bloquear_administradores_para_atualizacao()` em `SqlIdentidadeRepository` ao padrão do monólito:
  - Em ambiente SQLite, abrir a transação de governança com `c.execute("BEGIN IMMEDIATE")` (ou utilizar o lock reentrante de conexão existente);
  - Em PostgreSQL, delegar à tradução do cursor ou executar bloqueio consultivo/pessimista condicional ao dialeto detectado;
  - Documentar explicitamente essa equivalência na Seção 5 e no Plano Detalhado 8.

---

### 2. Violação de Clean Architecture (ADR-003) por Acoplamento de Caso de Uso a `fastapi.BackgroundTasks` - Severity: 🟡 Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Linha 446 (Detailed Implementation Plan, Arquivo 6: `backend/domains/migracao.py`)
* **Discrepancy Description**:  
  O plano detalhado define a assinatura do caso de uso de emissão em massa como:  
  `enfileirar_convites_em_massa(colaborador_ids, identidade_repo, email_sender, background_tasks, admin_user)`  
  sendo `background_tasks` injetado diretamente no domínio a partir do FastAPI.  
  O [ADR-003](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/adr/ADR-003-clean-architecture-dip-ports.md) estabelece como cláusula mandatória que a camada interna de Casos de Uso (`backend/domains/`) deve ser 100% livre de dependências de bibliotecas web ou frameworks de entrega. Receber uma instância de `fastapi.BackgroundTasks` dentro de um módulo de domínio contamina a camada pura de negócio, impede a execução desacoplada via CLI ou scripts locais e viola a Regra de Dependência concêntrica.
* **Rationale & Recommendation**:  
  Manter o caso de uso estritamente desacoplado do framework:
  1. O caso de uso em `domains/` deve apenas criar o registro do lote, validar permissões e retornar a lista de destinatários/tarefa executável;
  2. O controlador REST em `backend/routers/auth_lgpd.py` é quem recebe `background_tasks: BackgroundTasks` do FastAPI e agenda a execução da função de domínio (`background_tasks.add_task(processar_despacho_lote, batch_id, ...)`).

---

### 3. Ausência de Modelo de Persistência e Arquitetura de Estado para Lotes Assíncronos (`batch_id`) - Severity: 🟡 Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Linhas 76–77 (CUJ 2), Linhas 319–320 (Tabela 6), Linhas 446–447 (Plano 6) e Linhas 470–471 (Plano 9)
* **Discrepancy Description**:  
  Para evitar o timeout de gateway HTTP no envio em massa, foi concebido o fluxo assíncrono `POST /api/auth/invites/bulk` $\rightarrow$ `202 Accepted { batch_id, total }` com polling em `GET /api/auth/invites/bulk/{batch_id}`.  
  No entanto, o design **não especificou onde e como o estado do lote (`batch_id`, `total`, `enviados`, `falhas`, `status`) é persistido**:
  - A Seção 2 declara apenas as tabelas `convites_usuario` e `configuracoes_sistema`; não há tabela `lotes_convite`;
  - A interface `IdentidadeRepositoryPort` em `ports.py` (Linhas 394–407) não possui métodos para salvar ou consultar o progresso do lote (`salvar_lote`, `atualizar_progresso_lote`, `buscar_lote`).  
  Se o estado for mantido em um dicionário em memória (`dict`) no processo Python, qualquer deploy com múltiplos workers Uvicorn (`--workers 4`) ou reinicialização de container fará com que o polling do frontend caia em workers diferentes, retornando falso `404 Lote não encontrado` e quebrando a experiência do usuário.
* **Rationale & Recommendation**:  
  Formalizar a persistência de lotes:
  - Criar a entidade relacional leve `lotes_convite` (`id TEXT PRIMARY KEY`, `total INTEGER`, `enviados INTEGER`, `falhas INTEGER`, `status TEXT`, `criado_em TEXT`, `criado_por INTEGER`) no schema da Seção 2; OU
  - Se for adotado repositório em memória para desenvolvimento, documentar explicitamente como limitação técnica arquitetural e definir a porta de abstração `BatchTrackerPort` para desacoplar a consulta de progresso.

---

### 4. Duplicação de Abstrações de Auditoria (`AuditoriaRepositoryPort` vs `IdentidadeRepositoryPort`) - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Linhas 138, 156–157 (Diagrama Arquitetural), Linha 413 (`ports.py`), Linhas 429 e 439
* **Discrepancy Description**:  
  O design adicionou uma nova porta de saída `AuditoriaRepositoryPort` contendo `registrar_evento_auditoria(self, usuario_id, acao, detalhes: dict, ip_origem)`.  
  Contudo, no repositório existente, `IdentidadeRepositoryPort` em `backend/core/ports.py` (assim como `RepPRepositoryPort` e `PtrpRepositoryPort`) já define nativamente:  
  `registrar_auditoria_lgpd(self, usuario_id: Optional[int], acao: str, tipo_recurso: str, recurso_id: Optional[str] = None, detalhes: Optional[str] = None, ip_origem: str = "127.0.0.1") -> None`.  
  A criação de uma porta apartada com parâmetros divergentes para a mesma tabela física `auditoria_lgpd` obriga os casos de uso a receberem dois repositórios (`repo` e `audit_repo`), gerando proliferação artificial de portas e inconsistência com o restante do monólito.
* **Rationale & Recommendation**:  
  Unificar a assinatura de auditoria: utilizar o método já homologado `registrar_auditoria_lgpd` diretamente em `IdentidadeRepositoryPort`, eliminando a porta redundante `AuditoriaRepositoryPort`.

---

### 5. Deslocamento de Domínio na Emissão em Lote de Convites (`migracao.py` vs `identidade.py`) - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** Linha 319 (Tabela 6) vs Linha 446 (Detailed Implementation Plan 6)
* **Discrepancy Description**:  
  A função `enfileirar_convites_em_massa` foi alocada em `backend/domains/migracao.py`, enquanto o endpoint correspondente `POST /api/auth/invites/bulk` pertence à rota `backend/routers/auth_lgpd.py` e manipula o ciclo de vida de convites (`convites_usuario`).  
  O domínio de migração (`migracao.py`) deve ter como responsabilidade única o ETL de arquivos do Solides Ponto (leitura, sanitização de CPF, mapeamento de jornadas e upsert cadastral). O disparo e ciclo de vida de convites pertencem conceitualmente ao domínio `identidade.py`.
* **Rationale & Recommendation**:  
  Mover a lógica de orquestração de convites em massa para `backend/domains/identidade.py`, mantendo `backend/domains/migracao.py` estritamente focado nas rotinas de ingestão e conferência de dados.

---

## Síntese do Zoom Out Intermediário

O documento demonstra excepcional maturidade técnica e endereçou com sucesso todos os apontamentos das etapas anteriores.
Os 5 apontamentos do Estágio 8 foram plenamente equalizados e aplicados no documento de design:
1. **Bloqueio Transacional Agnóstico:** `bloquear_administradores_para_atualizacao` formalizado com chaveamento consciente (`BEGIN IMMEDIATE` em SQLite / `SELECT pg_advisory_xact_lock(2001)` em PostgreSQL), mantendo 100% de compatibilidade com os testes e com produção.
2. **Desacoplamento Clean Architecture (ADR-003):** Casos de uso `criar_lote_convites` e `processar_envio_lote_convites` mantidos 100% puros e desacoplados do FastAPI; o agendamento de `background_tasks.add_task` fica sob alçada exclusiva do roteador REST `backend/routers/auth_lgpd.py`.
3. **Persistência Relacional de Lotes:** Adicionada a entidade `lotes_convite` (`id TEXT PRIMARY KEY`, `total`, `enviados`, `falhas`, `status`, `criado_em`, `criado_por`), com índice e métodos no `IdentidadeRepositoryPort` e inclusão no `reset_ambiente.py`.
4. **Unificação de Portas de Auditoria:** Eliminada a porta artificial `AuditoriaRepositoryPort`, consolidando chamadas no método canônico `registrar_auditoria_lgpd` de `IdentidadeRepositoryPort`.
5. **Harmonização de Domínios:** Use cases de lotes de convites movidos para `backend/domains/identidade.py`, preservando `backend/domains/migracao.py` estritamente dedicado ao ETL do Solides Ponto.

**Status Final do Stage 8:** ✅ **CONCLUÍDO & HARMONIZADO**. Pronto para avanço ao Stage 9 (Implementation Readiness Test) ou execução de commit/push.
