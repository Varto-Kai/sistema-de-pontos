# Goldfish Annotated Review Report

**Target:** `docs/designs/provisionamento-onboarding-solides-multiadmin.md` (`Lines 1-368`)

## Prioritized Findings & AI Suggestions

### 1. Concurrency TOCTOU Race Condition on Multi-Admin Demotion/Inactivation [`egm-design`] - Severity: Blocker
* **Affected Scope:** [Lines 94-100](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L94-L100) (CUJ 5) & [Lines 282-304](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L282-L304) (Section 5)
* **Discrepancy Description:** The mathematical invariant `(total_admins_ativos - 1) < 2` is evaluated by querying `contar_admins_ativos()` followed by updating/inactivating the user. Under concurrent requests with 2 active admins, both could pass the invariant and inactivate both admins, leaving 0 admins.
* **Rationale:** Time-of-Check to Time-of-Use (TOCTOU) vulnerability can permanently lock out administrative access.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** The critique is valid and critical for financial and operational compliance.
* ***Proposed Edit:***
  * Location: Section 5 and CUJ 5
  * Change: Specify explicit transactional serialization / row-level locking (`SELECT ... FOR UPDATE` over administrative records in PostgreSQL, or exclusive transaction in SQLite) inside the use case before evaluating `(total_admins_ativos - 1) < 2`.

---

### 2. Bulk Invite Email Throttling & Synchronous HTTP Request Timeout [`egm-design`] - Severity: Major
* **Affected Scope:** [Lines 67-77](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L67-L77) (CUJ 2), [Lines 317](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L317) (Table 6), [Lines 361-363](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L361-L363) (NFR 2)
* **Discrepancy Description:** Sending 5,000 emails at 25/s takes ~3.3 minutes. A synchronous endpoint triggers HTTP 504 Gateway Timeout behind reverse proxies.
* **Rationale:** Cloudflare, AWS ALB, and Nginx drop HTTP connections after 30-60 seconds.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Valid production scaling constraint.
* ***Proposed Edit:***
  * Location: CUJ 2, Section 3 Sequence Diagram, Table 6, NFR 2
  * Change: Define `POST /api/auth/invites/bulk` as asynchronous returning `202 Accepted` with `{ "batch_id": "...", "total": N }`, and add polling endpoint `GET /api/auth/invites/bulk/{batch_id}` returning progress `{ total, enviados, falhas, status }`.

---

### 3. Ambiguity on User Record Creation vs. Invite Token State in Day-0 Lifespan [`egm-design`] - Severity: Major
* **Affected Scope:** [Lines 55-66](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L55-L66) (CUJ 1) & [Lines 268-280](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L268-L280) (Section 4)
* **Discrepancy Description:** Text mentions creating the initial user record in Day-0 lifespan, which could imply creating an unactivated row in `usuarios` without a valid password hash before onboarding completion.
* **Rationale:** Creating unactivated rows in `usuarios` creates authentication bypass and enumeration attack surface.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Technical clarity and security hardening.
* ***Proposed Edit:***
  * Location: CUJ 1 and Section 4
  * Change: Explicitly clarify that Day-0 lifespan creates *only* an entry in `convites_usuario` (`colaborador_id = NULL`, `role = 'admin'`). The row in `usuarios` is strictly instantiated upon `POST /api/auth/invites/complete`.

---

### 4. Missing Error Response Contracts in API Specification Table [`egm-structural`] - Severity: Major
* **Affected Scope:** [Lines 307-321](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L307-L321) (Section 6)
* **Discrepancy Description:** Table 6 lacks an explicit column or sub-clause mapping expected HTTP error codes and domain error payloads.
* **Rationale:** Design document standard requires explicit contract failure modes.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Ensures unambiguous implementation of exception handlers.
* ***Proposed Edit:***
  * Location: Section 6 Table
  * Change: Add column `Erros Esperados (Status & Exceção)` mapping HTTP 400, 403, 410, 422, 429 for each endpoint.

---

### 5. Repository File Modularization vs. Codebase Architecture Mismatch [`egm-structural`] - Severity: Major
* **Affected Scope:** [Lines 141-147](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L141-L147) & [Lines 450-459](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L450-L459)
* **Discrepancy Description:** The design cites `sql_identidade_repository.py` and `sql_migracao_repository.py`, whereas existing repository classes are centralized in `backend/repositories/sql_repositories.py`.
* **Rationale:** Reduces file proliferation and maintains consistency with existing codebase patterns.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Pragmatic codebase alignment.
* ***Proposed Edit:***
  * Location: Section 1 Diagram and Detailed Implementation Plan
  * Change: Clarify that implementations extend `SqlIdentidadeRepository` and `SqlMigracaoRepository` inside `backend/repositories/sql_repositories.py` (and re-exported via `backend/repositories/__init__.py`).

---

### 6. Forbidden Terminology: Usage of "batidas físicas" vs. Canonical Glossary [`egm-style`] - Severity: Nit
* **Affected Scope:** [Line 46](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L46)
* **Discrepancy Description:** Uses "batidas físicas" instead of canonical "marcações".
* **Rationale:** GLOSSARY.md compliance.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Direct adherence to project standards.
* ***Proposed Edit:***
  * Location: Line 46 (NG4)
  * Change: Replace "batidas físicas" with "marcações presenciais de ponto no REP-P".

---

### 7. Ambiguous Invite TTL for the 'Gestor' Role [`egm-style`] - Severity: Nit
* **Affected Scope:** [Line 11](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L11), [Line 33](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L33)
* **Discrepancy Description:** TTL tiers mention admin (24h) and colaborador (7d), leaving gestor undefined.
* **Rationale:** Completeness of business logic.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Eliminates ambiguity during domain implementation.
* ***Proposed Edit:***
  * Location: Overview, G2, Section 2.1
  * Change: Specify 24h para admin, 48h para gestor e 7 dias para colaborador.

---

### 8. Clean Architecture Syntax Discrepancy in Multi-Admin Validator [`egm-style` / `egm-design`] - Severity: Nit
* **Affected Scope:** [Lines 286-303](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L286-L303)
* **Discrepancy Description:** Code snippet uses OOP `self.` syntax instead of functional domain use case syntax with `repo.`.
* **Rationale:** Codebase stylistic consistency.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** Code alignment.
* ***Proposed Edit:***
  * Location: Section 5 snippet
  * Change: Replace `self.` with `repo.`.

---

### 9. Self-Service Resend Payload & Validate Contract Alignment [`egm-design`] - Severity: Nit
* **Affected Scope:** [Lines 83-84](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L83-L84), [Line 313](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/designs/provisionamento-onboarding-solides-multiadmin.md#L313)
* **Discrepancy Description:** When token is expired (HTTP 410), user needs to supply email for `resend-self`.
* **Rationale:** Frictionless user experience.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:** UX improvement for expired invites.
* ***Proposed Edit:***
  * Location: CUJ 3 and Table 6
  * Change: Specify that `GET /api/auth/invites/validate` on HTTP 410 returns `{"detail": "Convite expirado", "email": "...", "status": "expirado"}` allowing 1-click resend without manual re-typing.
