# Stage 9 Implementation Readiness Report: Provisionamento, Onboarding & Multi-Admin

**Target:** `docs/designs/provisionamento-onboarding-solides-multiadmin.md` (`Lines 389-612`)  
**Report File:** `implementation_readiness_report.md`

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-implementation-readiness` | completed |
| `egm-codebase-details` | completed |
| `egm-style` | completed |

## Severity Summary

- 🔴 **Blockers:** 2
- 🟡 **Major:** 8
- 🟢 **Nits:** 3

---

## Prioritized Findings (Blockers -> Major -> Nits)

### 1. Ausência de Campo de E-mail na Tabela `colaboradores` para Carga do Solides - Severity: Blocker
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Linhas 400-408 (`backend/database.py`), Linhas 455-456 (`backend/domains/identidade.py`), Linhas 458-468 (`backend/domains/migracao.py`)
* **Discrepancy Description:** No schema atual de `colaboradores` em `backend/database.py` (linhas 239-261), **não existe a coluna `email`** (o e-mail reside exclusivamente na tabela `usuarios`). O plano de migração do Solides prevê que a planilha CSV/XLSX importe os colaboradores com seus e-mails corporativos via `upsert_colaboradores_em_lote`. Porém, os colaboradores importados ainda não possuem conta na tabela `usuarios` (pois só ativam a conta no primeiro acesso via onboarding). Quando o administrador for emitir convites individuais ou em lote (`criar_lote_convites(colaborador_ids, ...)`), o sistema **não terá de onde recuperar o e-mail do colaborador**.
* **Rationale & Recommendation:** O plano deve incluir explicitamente no Target File 2 (`backend/database.py`) a adição da coluna `email TEXT` na tabela `colaboradores` (via query de migração idempotente ou atualização do schema `CREATE TABLE IF NOT EXISTS colaboradores`), especificando que `upsert_colaboradores_em_lote` persiste o e-mail em `colaboradores.email`.

---

### 2. Ciclo de Vida Transacional Incompleto em `IdentidadeRepositoryPort` para Lock Anti-TOCTOU - Severity: Blocker
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Linhas 409-429 (`backend/core/ports.py`), Linhas 475-480 (`backend/repositories/sql_repositories.py`), Linha 454 (`backend/domains/identidade.py`)
* **Discrepancy Description:** O plano declara o método `bloquear_administradores_para_atualizacao(self) -> None` em `IdentidadeRepositoryPort` para aplicar a trava matemática anti-TOCTOU sob lock pessimista (`BEGIN IMMEDIATE` / `pg_advisory_xact_lock`). No entanto, diferentemente de `SqlRepPRepository` (que gerencia `self._conn`, `iniciar_transacao_nsr()`, `confirmar_transacao()`, `desfazer_transacao()` e `fechar()`), `SqlIdentidadeRepository` é **totalmente stateless**, abrindo e fechando conexões efêmeras por método (`conn = get_connection() ... finally: conn.close()`). Se `bloquear_administradores_para_atualizacao` for executado em conexão efêmera, o lock é **descartado imediatamente** ao sair do método. Além disso, a porta `IdentidadeRepositoryPort` não declara métodos de commit/rollback/fechar.
* **Rationale & Recommendation:** Alinhar `IdentidadeRepositoryPort` e `SqlIdentidadeRepository` com o padrão já validado de `RepPRepositoryPort`: declarar métodos de transação (`iniciar_transacao_admin()`, `confirmar_transacao()`, `desfazer_transacao()` e `fechar()`) e manter a conexão ativa durante a validação de quórum (`contar_admins_ativos`) e persistência (`atualizar_role_usuario`/`inativar_usuario`) dentro da mesma transação.

---

### 3. Ausência de `contar_usuarios_ativos` na Porta de Identidade - Severity: Major
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Linhas 409-429 (`backend/core/ports.py`) & Linhas 504-511 (`backend/main.py`)
* **Discrepancy Description:** No Target File 11 (`backend/main.py`), a inicialização do lifespan executa a checagem idempotente: `se initial_email configurado, contar_usuarios_ativos() == 0 e contar_convites_por_email(initial_email) == 0`. Contudo, na expansão de `IdentidadeRepositoryPort` (Linhas 412-429), foram declarados apenas `contar_admins_ativos(self) -> int` e `contar_convites_por_email(self, email: str) -> int`. O método `contar_usuarios_ativos(self) -> int` foi omitido da porta e da implementação SQL, gerando `AttributeError` no startup do FastAPI.
* **Rationale & Recommendation:** Adicionar formalmente `contar_usuarios_ativos(self) -> int` no Target File 3 (`backend/core/ports.py`) e no Target File 8 (`backend/repositories/sql_repositories.py`), implementando a query `SELECT COUNT(*) as count FROM usuarios WHERE ativo = 1`.

---

### 4. Omissão de Target File: `backend/routers/dependencies.py` (Provedores DI) - Severity: Major
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Target Files to Create/Modify (Linhas 393-587)
* **Discrepancy Description:** O monólito modular Kairós centraliza todos os provedores de injeção de dependência (`Depends`) em `backend/routers/dependencies.py` (ADR-003). O novo roteador `backend/routers/migracao.py` necessita injetar `MigracaoRepositoryPort`, e `backend/routers/auth_lgpd.py` necessita de `EmailSenderPort`. No entanto, `backend/routers/dependencies.py` não consta na lista de Target Files a modificar, deixando o implementador sem definição de onde nem como instanciar essas dependências no framework FastAPI.
* **Rationale & Recommendation:** Incluir `backend/routers/dependencies.py` na lista de Target Files modificados, especificando as funções de fábrica `get_migracao_repo() -> MigracaoRepositoryPort` e `get_email_sender() -> EmailSenderPort` (comutando entre console e SMTP conforme `ENVIRONMENT`).

---

### 5. Dependência Faltante em `requirements.txt`: `python-multipart` - Severity: Major
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Target File 1 (`requirements.txt`, Linhas 395-399) & Target File 10 (`backend/routers/migracao.py`, Linhas 495-499)
* **Discrepancy Description:** O endpoint `POST /api/admin/migracao/solides` recebe uploads via `multipart/form-data` (`UploadFile` / `File`). No FastAPI, o processamento de multipart requer a biblioteca `python-multipart`. Atualmente, `requirements.txt` não lista `python-multipart`, e o Target File 1 adicionou apenas `openpyxl>=3.1.2`. Sem `python-multipart`, qualquer requisição ao endpoint de migração disparará `RuntimeError: Form data requires "python-multipart" to be installed`.
* **Rationale & Recommendation:** Adicionar `python-multipart>=0.0.9` ao Target File 1 (`requirements.txt`) junto com `openpyxl>=3.1.2`.

---

### 6. Omissão de Arquivos Frontend Obrigatórios: `core/auth/rbac.ts` e `layouts/Header.tsx` - Severity: Major
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Target File 17 (`frontend/src/App.tsx`, Linhas 553-558)
* **Discrepancy Description:** No frontend React, a proteção de rotas em `App.tsx` utiliza `<RequireRole roles={ROUTE_ROLES[path]}>`, onde `ROUTE_ROLES` está mapeado rigidamente em `frontend/src/core/auth/rbac.ts`. Se `/admin/convites` e `/admin/migracao` não forem mapeadas em `ROUTE_ROLES`, a constante retornará `undefined` e `RouteGuards.tsx` lançará um erro em tempo de execução (`TypeError: Cannot read properties of undefined (reading 'includes')`). Além disso, o menu de navegação em `Header.tsx` filtra `ALL_NAV_ITEMS` por perfil; sem alterar `Header.tsx`, os novos módulos administrativos ficarão inacessíveis na interface.
* **Rationale & Recommendation:** Adicionar `frontend/src/core/auth/rbac.ts` (para declarar as permissões das novas rotas para `['admin']`) e `frontend/src/layouts/Header.tsx` (para adicionar os itens de navegação correspondentes) à lista de Target Files do frontend.

---

### 7. Ambiguidade na Condição de Guarda dos Seeds de Usuário (`ENVIRONMENT`) - Severity: Major
* **Reviewer Lens:** `egm-implementation-readiness` (Zero-Decision Rule)
* **Affected Scope:** Linha 407 (`backend/database.py`)
* **Discrepancy Description:** A linha 407 especifica: "Condicionar os inserts de seeds de usuários estáticos (`admin123`, `gestor123`, `colab123`) estritamente a `ENVIRONMENT == "development"`, bloqueando sua inserção caso `ENVIRONMENT == "production"`." Ocorre que no arquivo de configuração de testes `tests/conftest.py`, a variável de ambiente é definida como `ENVIRONMENT = "test"`. Uma checagem estrita por `== "development"` impedirá o seed nos testes automatizados, quebrando a suíte inteira de regressão que depende dos logins padrão.
* **Rationale & Recommendation:** Eliminar a ambiguidade aplicando a regra de decisão zero: definir explicitamente no plano a verificação `if os.getenv("ENVIRONMENT", "development").lower() != "production":` ou `if os.getenv("ENVIRONMENT") in ("development", "test"):`.

---

### 8. Contrato de Auto-Login Não Especificado em `concluir_onboarding_convite` - Severity: Major
* **Reviewer Lens:** `egm-implementation-readiness` (Zero-Decision Rule)
* **Affected Scope:** Linha 451 (`backend/domains/identidade.py`) & Linha 532 (`frontend/src/features/auth/pages/OnboardingPage.tsx`)
* **Discrepancy Description:** O Target File 14 define: "Submissão via mutação `POST /api/auth/invites/complete` e redirecionamento com login automático." Contudo, a descrição do caso de uso na Linha 451 (`concluir_onboarding_convite`) não especifica o retorno de tokens de sessão (`access_token`, `user`), nem menciona a injeção do cookie HTTP-only `refresh_token` no endpoint (como ocorre em `POST /api/auth/login`). Sem essa especificação de contrato, o backend retornaria apenas um status genérico e a página de onboarding não conseguiria autenticar o usuário.
* **Rationale & Recommendation:** Especificar explicitamente que `POST /api/auth/invites/complete` emite o token JWT de sessão, define o cookie `refresh_token` e retorna o payload `{ "access_token": token, "token_type": "bearer", "user": user_dict }`, idêntico ao contrato de login.

---

### 9. Estrutura de Payload Indefinida para `ConviteExpiradoError` (HTTP 410) - Severity: Major
* **Reviewer Lens:** `egm-implementation-readiness` (Zero-Decision Rule)
* **Affected Scope:** Linha 442 (`backend/core/exceptions.py`), Linha 450 (`backend/domains/identidade.py`), Linha 531 (`frontend/src/features/auth/pages/OnboardingPage.tsx`)
* **Discrepancy Description:** O plano instrui que em caso de token expirado (`HTTP 410 Gone`), o endpoint `GET /api/auth/invites/validate` deve retornar o e-mail do colaborador para alimentar o botão de auto-serviço na UI. No entanto, o manipulador global `domain_error_handler` em `backend/main.py` retorna `{"detail": exc.detail}`. Se `exc.detail` for passado como string simples, o frontend não encontrará a propriedade `email`.
* **Rationale & Recommendation:** Definir no plano a estrutura exata do erro: `ConviteExpiradoError` deve definir `self.detail = {"mensagem": "Convite expirado.", "email": email}` para que a resposta JSON entregue `{ "detail": { "mensagem": "...", "email": "..." } }` consumível pela `OnboardingPage`.

---

### 10. Desvio no Layout de Diretórios de Testes Automatizados - Severity: Major
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** Target Files 18, 19, 20 (Linhas 559-586) & Verification Plan (Linhas 592-595)
* **Discrepancy Description:** O plano propõe a criação dos testes em subdiretórios `tests/unit/` e `tests/integration/` e comanda `pytest tests/unit/... tests/integration/...`. No repositório Kairós, todos os testes residem na raiz de `tests/` sob o padrão `tests/test_*.py` (conforme configurado em `pytest.ini: testpaths = tests` e detalhado no padrão `docs/agents/qa-sdd-agent.md`). A criação de subpastas quebra a convenção canônica do projeto.
* **Rationale & Recommendation:** Normalizar os caminhos dos novos arquivos de teste para a raiz da pasta de testes:
  - `tests/test_convites_domain.py`
  - `tests/test_solides_migracao.py`
  - `tests/test_onboarding_lifecycle.py`
  Atualizar os comandos no Verification Plan para:
  `pytest tests/test_convites_domain.py tests/test_solides_migracao.py tests/test_onboarding_lifecycle.py -v`

---

### 11. Lista de Tabelas Incompleta em `reset_ambiente.py` - Severity: Nit
* **Reviewer Lens:** `egm-codebase-details`
* **Affected Scope:** Target File 13 (`reset_ambiente.py`, Linhas 517-521)
* **Discrepancy Description:** O plano orienta incluir as tabelas `convites_usuario`, `configuracoes_sistema` e `lotes_convite` no array `tabelas_transacionais`. Porém, em `reset_ambiente.py` existe também o array `todas_tabelas` (linhas 72-84), que gera a telemetria pós-limpeza.
* **Rationale & Recommendation:** Especificar a inclusão das três tabelas tanto em `tabelas_transacionais` quanto em `todas_tabelas` para manter a telemetria do script consistente.

---

### 12. Gestão de Conexão no Throttling de `BackgroundTasks` - Severity: Nit
* **Reviewer Lens:** `egm-implementation-readiness`
* **Affected Scope:** Linhas 456 e 490
* **Discrepancy Description:** O processamento em lote de até 5.000 e-mails com throttling de 25/s levará até ~200 segundos. O plano não explicita que `processar_envio_lote_convites` deve operar com ciclo próprio de conexão ou transações curtas por lote, para não segurar uma única conexão do pool durante todo o intervalo de background.
* **Rationale & Recommendation:** Documentar no caso de uso que o loop de envio em lote deve comitar o progresso periodicamente a cada N envios e não reter locks de longa duração.

---

### 13. Omissão da Verificação de Governança Git / GitHub Issues no Verification Plan - Severity: Nit
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** Verification Plan (Linhas 589-609)
* **Discrepancy Description:** `AGENTS.md` §3 e `docs/agents/issue-tracker.md` estabelecem como regra inviolável a criação prévia de issue via `python tools/gh_issues.py create`, vinculação do commit (`closes #XX`) e validação pelo hook `.githooks/commit-msg`. O Verification Plan não menciona essa etapa mandatória de governança do repositório.
* **Rationale & Recommendation:** Adicionar o item "Validação de Governança Git & GitHub Issues" no Verification Plan, instruindo a validação via `python tools/gh_issues.py list` e verificação do hook de commit.

---

## Conclusão da Auditoria Stage 9
O design detalhado está tecnicamente avançado e bem estruturado.
Todas as 13 recomendações da auditoria foram formalmente resolvidas e incorporadas ao documento de design `docs/designs/provisionamento-onboarding-solides-multiadmin.md`:
1. **Coluna `colaboradores.email`:** Adicionada no DDL e migração idempotente, garantindo persistência do e-mail corporativo antes da criação da conta de usuário.
2. **Ciclo de Vida Transacional:** `IdentidadeRepositoryPort` e `SqlIdentidadeRepository` expandidos com métodos `iniciar_transacao_admin()`, `confirmar_transacao()`, `desfazer_transacao()` e `fechar()`, mantendo conexão aberta durante o bloqueio anti-TOCTOU.
3. **Método `contar_usuarios_ativos`:** Adicionado à porta e ao repositório SQL para suporte ao startup idempotente no lifespan.
4. **Provedores de Injeção de Dependências:** `backend/routers/dependencies.py` adicionado aos arquivos alvo com `get_migracao_repo()` e `get_email_sender()`.
5. **Dependência Multipart:** `python-multipart>=0.0.9` adicionado ao `requirements.txt`.
6. **Mapeamento Frontend de RBAC e Navegação:** `frontend/src/core/auth/rbac.ts` e `frontend/src/layouts/Header.tsx` adicionados aos arquivos alvo.
7. **Guarda de Seeds Desacoplada:** Condição de seed atualizada para `if os.getenv("ENVIRONMENT", "development").lower() in ("development", "test"):`.
8. **Contrato de Auto-Login:** Especificado retorno de JWT `{ access_token, token_type: "bearer", user }` e injeção do cookie `refresh_token` em `POST /api/auth/invites/complete`.
9. **Estrutura Estruturada de Erro (HTTP 410):** `ConviteExpiradoError` estruturado com `self.detail = {"mensagem": "...", "email": email}` para consumo na UI.
10. **Normalização de Diretórios de Testes:** Caminhos de testes alinhados à convenção do projeto na raiz de `tests/` (`test_convites_domain.py`, `test_solides_migracao.py`, `test_onboarding_lifecycle.py`).
11. **Limpeza Completa no Reset:** Tabelas `convites_usuario`, `configuracoes_sistema` e `lotes_convite` incluídas em `tabelas_transacionais` e `todas_tabelas`.
12. **Ciclos Curtos em Background Tasks:** Documentado que `processar_envio_lote_convites` opera em conexões curtas com commits periódicos a cada 25 envios.
13. **Governança Git no Plano de Verificação:** Adicionado passo de validação de issues, commits e hooks de governança.

**Status Final:** ✅ **APROVADO & PRONTO PARA IMPLEMENTAÇÃO (ZERO-DECISION RULE ATINGIDA)**.
