# Stage 7 Critic Review Report: `docs/designs/provisionamento-onboarding-solides-multiadmin.md`

**Target:** `docs/designs/provisionamento-onboarding-solides-multiadmin.md` (`Lines 1-368, FeatureRange`)  
**Standard:** `feature-spec-standard`  
**Report File:** `critic_report.md`  

---

## Reviewer Status

| Reviewer | Lens | Status |
| :--- | :--- | :--- |
| `egm-design` | UX & Architecture (ADR-003, Concurrency, Security, Lifespan) | `completed` |
| `egm-structural` | Structural Layout against Design Document Standard | `completed` |
| `egm-style` | Technical Copy Precision & Canonical Glossary (GLOSSARY.md) | `completed` |

---

## Severity Summary

* 🔴 **Blocker (1):** Concurrency TOCTOU race condition on Multi-Admin invariant validation.
* 🟡 **Major (4):** Bulk invite HTTP timeout under high volume; Day-0 user creation vs. token state ambiguity; missing negative response error contracts in API table; repository architecture modularization mismatch.
* 🟢 **Nit (4):** Glossary violation ("batidas físicas"); TTL ambiguity for role `gestor`; OOP `self` vs. functional port passing syntax in Section 5 snippet; resend-self payload ergonomics on expired token.

---

## Prioritized Findings (Blockers -> Major -> Nits)

### 1. TOCTOU Race Condition in Multi-Admin Demotion/Inactivation - Severity: 🔴 Blocker
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Lines 94–100 (CUJ 5) & Lines 282–304 (Section 5: Invariante Matemática de Governança Multi-Admin)
* **Discrepancy Description:**  
  The mathematical invariant `(total_admins_ativos - 1) < 2` is evaluated by querying `contar_admins_ativos()` followed by updating/inactivating the user. In a concurrent multi-tenant/multi-admin environment where exactly 2 admins are active, if two simultaneous requests to `DELETE /api/auth/users/{id}` or `PATCH /api/auth/users/{id}/role` arrive (or both admins attempt to demote/inactivate each other at the same time), both requests will read `total_admins_ativos == 2`, pass the invariant check concurrently, and proceed to inactivate/demote both administrators. This reduces the number of active corporate admins to 0, permanently breaking operational access and violating the core governance invariant.
* **Rationale & Recommendation:**  
  The check must be guarded against Time-of-Check to Time-of-Use (TOCTOU) races. Mandate an explicit pessimistic database lock or transactional serialization (e.g., PostgreSQL `SELECT pg_advisory_xact_lock(...)` ou `SELECT ... FOR UPDATE` over administrative records / SQLite transaction lock) within the use case transaction in `backend/domains/identidade.py` before querying `contar_admins_ativos()` and updating the target user status.

---

### 2. Bulk Invite Email Throttling & Synchronous HTTP Request Timeout - Severity: 🟡 Major
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Lines 67–77 (CUJ 2), Lines 234–237 (Sequence Diagram), Line 317 (API Contracts Table), Lines 361–363 (NFR 2)
* **Discrepancy Description:**  
  Section NFR 2 states that the import engine processes up to 5,000 employees from Solides Ponto, and dispatches bulk emails with a safety throttle of 25 emails/s. Sending 5,000 emails at 25/s takes **200 seconds (~3.33 minutes)**. In Table 6, `POST /api/auth/invites/bulk` is documented as a standard synchronous endpoint returning `200 OK + total disparado`. In production environments (behind Nginx, AWS ALB, Cloudflare, or Traefik), synchronous HTTP requests exceeding 30–60 seconds will suffer client/gateway timeout disconnects (`504 Gateway Timeout`), leaving the client without status and risking duplicate retries or unhandled partial failures.
* **Rationale & Recommendation:**  
  Specify that bulk email dispatching executes asynchronously (via FastAPI `BackgroundTasks` or an async task runner). The endpoint should return `202 Accepted` with a `batch_id` payload, accompanied by a status polling contract (`GET /api/auth/invites/bulk/{batch_id}`) providing real-time metrics: `{ total, sent, failed, status: "in_progress" | "completed" }`.

---

### 3. Ambiguity on User Record Creation vs. Invite Token State in Day-0 Lifespan - Severity: 🟡 Major
* **Reviewer Lens:** `egm-design`
* **Affected Scope:** Lines 55–66 (CUJ 1) & Lines 268–280 (Section 4: Ciclo de Vida do Day-0)
* **Discrepancy Description:**  
  Line 60 states that during lifespan startup, the system "cria o registro inicial para victor.lacerda@provedor.com.br com role admin e emite o token descartável de 24h". It is ambiguous whether this creates an unactivated row in table `usuarios` immediately or solely an entry in `convites_usuario`. If a row in `usuarios` is created before onboarding completion, it would either lack a password hash or contain a dummy placeholder, introducing an authentication bypass/enumeration risk. Conversely, if `usuarios` is only inserted upon `POST /api/auth/invites/complete`, `contar_usuarios_ativos()` will remain 0 during the entire pending onboarding window.
* **Rationale & Recommendation:**  
  Explicitly specify in Section 4 and CUJ 1 that Day-0 bootstrapping creates *only* an entry in `convites_usuario` with `colaborador_id = NULL` and `role = 'admin'`. The record in `usuarios` is strictly instantiated during `POST /api/auth/invites/complete` once the user defines their password and accepts LGPD terms. Confirm that the lifespan check `repo.contar_usuarios_ativos() == 0 and repo.contar_convites_por_email(initial_email) == 0` guarantees complete restart idempotency while the Day-0 invite remains pending.

---

### 4. Missing Error Response Contracts in API Specification Table - Severity: 🟡 Major
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Lines 307–321 (Section 6: Especificação dos Contratos de API)
* **Discrepancy Description:**  
  Under the `feature-spec-standard`, contract tables must define boundary behaviors and failure modes. Table 6 lists `Método`, `Endpoint`, `Autenticação / RBAC`, `Payload / Query`, `Resposta de Sucesso`, and `Descrição`, but omits explicit HTTP error status codes and payload structures for domain exceptions (e.g., HTTP 400 `ConviteInvalidoError`, HTTP 403 `MultiAdminViolationError`, HTTP 410 `ConviteExpiradoError`, HTTP 422 `MigracaoFormatoInvalidoError`, HTTP 429 `RateLimitExceededError`).
* **Rationale & Recommendation:**  
  Add an `Erros Esperados (Status & Código)` column to Table 6 or an Error Response Matrix sub-clause detailing exact status codes, payload shapes (`{"detail": "..."}` or structured domain error JSON), and their corresponding domain exceptions.

---

### 5. Repository File Modularization vs. Codebase Architecture Mismatch - Severity: 🟡 Major
* **Reviewer Lens:** `egm-structural`
* **Affected Scope:** Lines 141–147 (Section 1: Infraestrutura & Persistência) & Lines 450–459 (Section Detailed Implementation Plan)
* **Discrepancy Description:**  
  The architecture diagram and detailed implementation plan specify `repositories/sql_identidade_repository.py` and `repositories/sql_migracao_repository.py`. However, the existing repository structure in the repository centralizes all SQL implementations in `backend/repositories/sql_repositories.py` (which exposes `SqlIdentidadeRepository`, `SqlRepPRepository`, etc.). The design does not state whether it intends a refactoring to split `sql_repositories.py` into modular per-domain files or to add implementations into `sql_repositories.py`.
* **Rationale & Recommendation:**  
  Explicitly clarify whether `backend/repositories/sql_repositories.py` is being refactored/split into domain-scoped modules (`sql_identidade_repository.py`, `sql_migracao_repository.py`) or if `SqlIdentidadeRepository` should continue being extended directly inside `backend/repositories/sql_repositories.py` and re-exported via `backend/repositories/__init__.py`.

---

### 6. Forbidden Terminology: Usage of "batidas físicas" vs. Canonical Glossary - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** Line 46 (Section Non-Goals, NG4)
* **Discrepancy Description:**  
  Line 46 states: *"O status do onboarding não bloqueia batidas físicas no totem, relógio ou aplicativo offline via credencial delegada."*  
  GLOSSARY.md under `Coleta de Ponto (REP-P)` designates `batida` as an anti-pattern term to avoid (*"Avoid: Batida bruta, log de ponto, evento de relógio"*), requiring the canonical term `Marcação`.
* **Rationale & Recommendation:**  
  Replace *"batidas físicas"* with *"marcações presenciais de ponto"* or *"marcações no REP-P físico"*.

---

### 7. Ambiguous Invite TTL for the 'Gestor' Role - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-style`
* **Affected Scope:** Line 11 (Overview), Line 33 (Goal G2), Line 177 (Table Schema), Line 425 (domains/identidade.py)
* **Discrepancy Description:**  
  The text repeatedly specifies *"24 horas para administradores e 7 dias para colaboradores"* (or *"perfis administrativos vs. colaboradores operacionais"*). Table `convites_usuario` defines `role CHECK(role IN ('admin', 'gestor', 'colaborador'))`. However, the specification does not explicitly establish whether the `gestor` role belongs to the 24-hour administrative TTL tier or the 7-day operational TTL tier.
* **Rationale & Recommendation:**  
  Clarify the TTL for `gestor` explicitly in Goal G2, Section 2.1, and Section 5 (e.g., *"TTL de 24 horas para perfis administrativos (`admin`), 48 horas para `gestor` e 7 dias para `colaborador`"*).

---

### 8. Clean Architecture Syntax Discrepancy in Multi-Admin Validator - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-style` / `egm-design`
* **Affected Scope:** Lines 286–303 (Section 5: Invariante Matemática de Governança Multi-Admin) vs. Line 430
* **Discrepancy Description:**  
  Section 5 shows the code snippet as an instance method `def validar_restricao_multi_admin(self, user_id_alvo: int, ...)` invoking `self.buscar_usuario_por_id` and `self.contar_admins_ativos()`, resembling a repository class method. However, in `backend/domains/identidade.py` and line 430, domain use cases are defined as pure functions taking repository ports: `def validar_restricao_multi_admin(user_id_alvo: int, repo: IdentidadeRepositoryPort, nova_role: Optional[str] = None, inativando: bool = False):`.
* **Rationale & Recommendation:**  
  Align the snippet in Section 5 with the functional domain pattern used throughout `backend/domains/identidade.py` by replacing `self.` with `repo.`.

---

### 9. Self-Service Resend Payload & Validate Contract Alignment - Severity: 🟢 Nit
* **Reviewer Lens:** `egm-design` / `egm-structural`
* **Affected Scope:** Lines 83–84 (CUJ 3, Cenário B), Line 313 (Table 6), Line 508 (OnboardingPage.tsx)
* **Discrepancy Description:**  
  In CUJ 3 Scenario B, a collaborator accessing an expired link clicks *"Reenviar novo link para meu e-mail"*. Table 6 defines `POST /api/auth/invites/resend-self` expecting `{ email }`. However, when `GET /api/auth/invites/validate` receives an expired token, it raises `ConviteExpiradoError` (HTTP 410). If the HTTP 410 response does not return the associated email, the frontend will not have the email address unless the user manually types it into an input field.
* **Rationale & Recommendation:**  
  Specify that `GET /api/auth/invites/validate`, when returning HTTP 410 (Expired), includes `{"email": "...", "status": "expirado"}` in its response body, or permit `POST /api/auth/invites/resend-self` to optionally accept `{ "token": "..." }` as payload to trigger single-click resubmission directly from the expired token.
