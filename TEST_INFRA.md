# Test Infrastructure Specification — Kairós Platform (Portaria MTP 671 & LGPD)

> **Document Version:** 1.0.0  
> **Status:** Active & Authoritative  
> **Target System:** Kairós (Frontend: React 19 + TypeScript + Tailwind CSS v4 / Backend: FastAPI + SQLite/PostgreSQL 18)  
> **Methodology:** 4-Tier Opaque-Box E2E Testing with Dual-Track Architectural Independence

---

## 1. Overview & Architectural Philosophy

The Kairós E2E test infrastructure establishes an autonomous, opaque-box testing framework strictly derived from user requirements (`ORIGINAL_REQUEST.md`), architectural contracts (`PROJECT.md`), and regulatory statutes (Portaria MTP nº 671/2021, CLT Art. 58/73, and LGPD Lei 13.709/2018).

### Dual-Track Strategy
To guarantee complete testing integrity, the E2E test suite operates on a parallel track independent from ongoing milestone implementation workers:
1. **Opaque-Box Evaluation**: The test suite treats the system as a black box, verifying external interfaces, HTTP responses, cryptographic contracts, and frontend build artifacts without coupling to internal component implementations.
2. **Authoritative Oracles**: Every expectation is derived from formal mathematical specifications, legal statutes, or system contracts (e.g., SVG donut geometry $r=32, C=201$, SHA-256 recursive chaining, Haversine 200m radius, HMAC-SHA256 offline credentials).
3. **Progressive & Deterministic Validation**: Tests run against the unified FastAPI backend and static frontend build distribution (`frontend/dist`), maintaining strict database isolation and idempotent repeatability.

---

## 2. Test Environment & Prerequisites

### Runtime Dependencies
- **Python**: 3.12+ (or 3.10+) with `fastapi`, `uvicorn`, `pytest>=8.0.0`, `httpx>=0.27.0`, `pydantic>=2.7.0`, `sqlalchemy>=2.0.30`, `pyjwt>=2.8.0`.
- **Node.js**: v18+ with `npm` (frontend building via Vite 6 + TypeScript 5.7).
- **Database**: SQLite default (`pontos.db`) with automatic SQLAlchemy fallback for PostgreSQL 18.
- **Port / Server**: In-process `fastapi.testclient.TestClient` for millisecond test execution; compatible with live `http://localhost:8000` via `python run.py`.

### Database Reset & Pristine State Oracle
The script `python reset_ambiente.py` provides the canonical factory reset mechanism:
- Truncates all 7 transactional tables: `marcacoes`, `ajustes`, `espelho_mensal`, `competencias`, `auditoria_lgpd`, `termos_consentimento_lgpd`, `credenciais_offline`.
- Resets SQLite sequences (`sqlite_sequence`) ensuring sequential NSR starts deterministically at `#000000001`.
- Populates seed base fixtures (Company ID 1, 3 Collaborators, 4 RBAC Users, 7 standard payroll rubrics).

---

## 3. Directory Layout & Test Suite Structure

```
tests/e2e/
├── __init__.py                                 # Package marker
├── conftest.py                                 # Global pytest fixtures, DB isolation, auth helpers
├── runner.py                                   # Standalone CLI test runner with ANSI reporting
├── test_tier1_feature_coverage.py              # Tier 1: Core Feature Coverage (>=5 tests/feature)
├── test_tier2_boundary_corner_cases.py         # Tier 2: Boundary & Corner Cases (>=5 tests/feature)
├── test_tier3_cross_feature_combinations.py    # Tier 3: Pairwise & Multi-Feature Workflows
└── test_tier4_real_world_scenarios.py          # Tier 4: End-to-End User & Manager Lifecycles
```

---

## 4. 4-Tier Test Taxonomy

### Tier 1: Feature Coverage (Core Requirements)
Covers all primary happy paths and functional requirements with $\ge 5$ tests per feature:
1. **RBAC & Authentication (5 tests)**:
   - Colaborador login and JWT access token issuance.
   - Gestor login with team management privileges.
   - Admin login with full fiscal audit privileges.
   - Role enforcement and HTTP 403 Forbidden on unauthorized resource access.
   - `/api/auth/me` session payload validation matching `UserSession` interface contract.
2. **Bater Ponto / Punch Clock (5 tests)**:
   - Online punch registration with valid non-repudiation password and comprovante receipt.
   - Password confirmation rejection on incorrect password (HTTP 401).
   - Portaria 671 collector switching (`01-App`, `02-Web`, `03-Desk`).
   - Sede GPS geofence telemetry and Haversine distance tracking.
   - Idempotency preservation: identical `idempotency_key` returns prior receipt without consuming new NSR.
3. **4 Circular SVG Donuts (5 tests)**:
   - SVG geometry compliance ($r=32$, $C=201$, `stroke-dasharray="201"`).
   - "Jornada Hoje" progress offset formula: $201 \times (1 - p/100)$.
   - "Etapas Dia 4/4" stage progression calculation across 4 daily stages.
   - "Tolerância Art. 58" adherence ring (10 min daily tolerance window).
   - "Fé Pública 100% REP-P" cryptographic integrity calculation.
4. **Weekly Hours Bar Chart (5 tests)**:
   - 7-column data structure (Segunda to Domingo).
   - Expected vs. worked hours balance diff calculation.
   - Active day highlighting with `#FF4800` accent styling.
   - Overtime vs. deficit color categorizations.
   - Weekend and non-worked days zero-fill handling.
5. **Manager Presence & Scales (5 tests)**:
   - Real-time team presence roster listing.
   - Contract scale adherence (`5x2` 480 min vs. `12x36` 720 min).
   - Live presence status computation (Present, Interval, Absent).
   - Department and hierarchy filtering by manager scope.
   - LGPD sensitive field masking for non-administrative roles.
6. **Hours Bank Breakdown (5 tests)**:
   - Consolidated hours bank metrics (`positivo`, `negativo`, `normal`).
   - Database `saldo_banco_minutos` synchrony with monthly apuration totals.
   - Positive credit calculation for overtime worked beyond daily schedule.
   - Negative debit calculation for delays and unexcused absences.
   - Inactive hours bank routing to payroll overtime rubrics (050/100).
7. **PTRP Daily Sheet & Adjustments (5 tests)**:
   - Monthly PTRP daily sheet apuration query (`/api/tratamento/{id}/{mes_ano}`).
   - Automatic occurrence detection (ATRASO, INTERVALO_IRREGULAR, FALTA_BATIDA).
   - Adjustment request submission with justification and legal reason.
   - Adjustment query filtering by collaborator and status.
   - Closed competence immutability blocking new adjustments.
8. **REP-P Tipo 7 Ledger & Receipts (5 tests)**:
   - Raw markings ledger listing sorted by monotonic 9-digit NSR.
   - SHA-256 recursive chaining verification ($\text{Hash}_i = \text{SHA-256}(\text{NSR}_i + ... + \text{Hash}_{i-1})$).
   - Fiscal receipt format compliance per Portaria 671 Art. 79.
   - Global cryptographic integrity audit (`/api/fiscal/verificar-integridade`).
   - AFD (Arquivo-Fonte de Dados) text export compliance.

### Tier 2: Boundary & Corner Cases
Covers extreme conditions, error handling, security constraints, and network limits ($\ge 5$ tests per feature):
1. **GPS 200m Perimeter Boundary (5 tests)**:
   - Distance = 0m (exact center of sede `-23.561414, -46.655881`).
   - Distance = 199m (inside boundary).
   - Distance = 200.0m (boundary threshold).
   - Distance > 200m (outside geofence: flags `FORA_GEOFENCE` without blocking punch per Portaria 671).
   - Null coordinates or missing GPS hardware simulation.
2. **Offline Queue Monotonic Sequence (5 tests)**:
   - Sequential monotonic markers committed in strict order.
   - Out-of-order sequence synchronization handling.
   - Duplicate monotonic sequence prevention.
   - HMAC-SHA256 signature verification rejection on tampered payload.
   - Batch sync endpoint atomicity (`/api/ponto/sincronizar`).
3. **Time Divergence > 5 min (5 tests)**:
   - Zero divergence synchronized client/server clock.
   - Divergence $\le 5$ min accepted as normal drift.
   - Clock lag $> 5$ min flagged with `DESVIO_RELOGIO_DETECTADO`.
   - Clock ahead $> 5$ min flagged for anti-fraud review.
   - Malformed timestamp handling (HTTP 422).
4. **Empty Adjustments & Invalid Payloads (5 tests)**:
   - Whitespace-only justification rejected with validation error.
   - Missing required date/time parameters rejected (HTTP 422).
   - Non-existent collaborator identifier rejection.
   - Invalid adjustment type rejection (must be in enum).
   - Future date adjustment restrictions.
5. **Invalid Credentials & Authentication Boundaries (5 tests)**:
   - Wrong password returns generic 401 Unauthorized.
   - Non-existent email returns identical generic 401 Unauthorized (anti-enumeration).
   - Empty credentials return HTTP 422.
   - SQL Injection payloads safely sanitized with parameterized queries.
   - Inactive user account access denied.
6. **Rate Limiting & Rapid Punch Flooding (5 tests)**:
   - Anti-brute force rate limiting (HTTP 429 after 5 failed logins with `Retry-After`).
   - Rapid-fire punch submissions within 60s flagged as `POSSIVEL_DUPLICIDADE`.
   - Identical timestamp collisions serialized without NSR gaps.
   - Concurrency stress test across multiple simulated employees.
   - Idempotency token deduplication under concurrent transmission.

### Tier 3: Cross-Feature Combinations (Pairwise & Multi-Feature Interactions)
Validates interactions across the architectural boundaries:
1. **Full Punch $\to$ PTRP Occurrence $\to$ Adjustment Deliberation $\to$ Hours Bank Update $\to$ Tipo 7 Immutability**:
   - Employee logs delayed entry $\to$ generates ATRASO in PTRP $\to$ employee submits adjustment $\to$ manager approves adjustment (with EC-002 self-approval blocking) $\to$ hours bank recalculates $\to$ raw Tipo 7 ledger remains permanently unchanged.
2. **Offline Batch Sync $\to$ Cryptographic Chain Integration $\to$ Fiscal Audit Verification**:
   - Device issues signed offline credential $\to$ 3 offline punches generated with HMAC-SHA256 $\to$ batch synced $\to$ verified integrated into SHA-256 chain $\to$ `/api/fiscal/verificar-integridade` reports 100% integrity.
3. **Monthly Competence Closure $\to$ Timesheet Signature $\to$ Reopening Versioning**:
   - Month closed by manager $\to$ timesheet electronically signed by employee $\to$ administrator reopens competence with formal motive $\to$ version increments from 1 to 2 $\to$ re-deliberation verified.
4. **Payroll Export (Rubricas 001/050/100/400) $\to$ AEJ / AFD Alignment**:
   - Closed competence exported $\to$ normal hours, overtime 50%, overtime 100%, and hours bank rubrics match AEJ calculation.
5. **Frontend Build Dist Integration & RBAC Route Guard Verification**:
   - Static assets served via FastAPI root (`/`, `/assets/*`) $\to$ index.html integrity verified $\to$ React Router route guard rules simulated against `ROUTE_ROLES` contract.

### Tier 4: Real-World Application Scenarios
End-to-end full lifecycle simulations:
1. **Complete Employee Daily Lifecycle**:
   - Login $\to$ check empty donuts $\to$ punch Entrada (08:00) $\to$ punch Saída Intervalo (12:00) $\to$ punch Retorno (13:00) $\to$ punch Saída (17:00) $\to$ verify 100% 4/4 etapas, 480 min worked, donut completion, bar chart update, and receipt generation.
2. **Manager Supervisory & Compliance Deliberation Lifecycle**:
   - Gestor login $\to$ review TeamHub KPI cards and live presence table $\to$ inspect hours bank summary $\to$ deliberate on team adjustment requests $\to$ inspect REP-P Tipo 7 ledger and receipts $\to$ perform fiscal integrity audit and export AFD/AEJ.

---

## 5. Execution Guide

### Running via Pytest
```powershell
# Run the complete E2E test suite
python -m pytest tests/e2e -v

# Run a specific tier
python -m pytest tests/e2e/test_tier1_feature_coverage.py -v
python -m pytest tests/e2e/test_tier2_boundary_corner_cases.py -v
python -m pytest tests/e2e/test_tier3_cross_feature_combinations.py -v
python -m pytest tests/e2e/test_tier4_real_world_scenarios.py -v
```

### Running via Standalone E2E Runner
```powershell
# Run all tiers with structured ANSI summary
python tests/e2e/runner.py

# Run specific tier with verbose output
python tests/e2e/runner.py --tier 1 --verbose
python tests/e2e/runner.py --tier 2
python tests/e2e/runner.py --tier 3
python tests/e2e/runner.py --tier 4
```

### Resetting Test Environment
```powershell
# Reset database to factory pristine state before or after test runs
python reset_ambiente.py
```

---

## 6. Authoritative Oracle Specifications

| Feature | Reference Oracle | Authoritative Truth |
|---|---|---|
| Donut Ring Math | `PROJECT.md` & `frontend/legacy/index.html` | $r=32$, $C = 2 \times \pi \times 32 \approx 201.06$, $\text{offset} = 201 \times (1 - p/100)$ |
| GPS Geofence | Portaria 671 & `backend/domains/rep_p.py` | Sede: $(-23.561414, -46.655881)$, radius $\le 200$m. If $>200$m, flag `FORA_GEOFENCE` (no punch block). |
| Tipo 7 Hash | Portaria 671 Art. 79 | $\text{SHA-256}(\text{NSR} + \text{"7"} + \text{DH\_Marcacao} + \text{CPF} + \text{DH\_Gravacao} + \text{Coletor} + \text{Conexao} + \text{Hash\_Ant})$. Genesis: 64 zeros. |
| Time Drift | Portaria 671 NTP sync | Deviation $> 5$ minutes triggers `DESVIO_RELOGIO_DETECTADO`. |
| EC-002 Governance | Portaria 671 & SDD Spec 001 | Managers forbidden from auto-approving own punch adjustments (HTTP 403). |
| CLT Tolerances | CLT Art. 58 § 1º | 5 min per punch, max 10 min daily. If exceeded, entire duration is counted. |
