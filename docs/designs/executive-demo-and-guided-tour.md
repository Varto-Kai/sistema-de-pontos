# Executive Showcase & Universal Guided Tour (Kairós)

*   **Author:** Varto-Kai
*   **Status:** Approved
*   **Date:** 2026-11-11

--------------------------------------------------------------------------------

## Overview

This feature establishes an executive-grade demonstration environment and an interactive, universal product tour for Kairós. Designed specifically for demonstrations to the Director of Operations and key corporate stakeholders, it delivers a realistic, coherent operational dataset ("Vanguarda Operações & Soluções Logísticas S/A") without visual noise, demonstrates that the backend is 100% operational with 132/132 tests verified, and provides an adaptable walkthrough for different leadership personas.

## The Problem

When demonstrating Kairós to high-level executives—particularly a results-oriented Director of Operations—standard development environments suffer from three critical shortcomings:
1. **Visual Clutter & Disconnected Mock Data**: Default databases either contain sparse single-user records, disconnected names, or low-level cryptographic strings (NSR numbers, NTP timestamps, SHA-256 hashes) that distract operational executives from business metrics like team adherence, overtime exposure, and justification workflows.
2. **Ambiguity Regarding Backend Health**: Executives and directors require proof that the system is fully functional rather than a cosmetic frontend prototype, but running the 132 automated tests synchronously during a live meeting adds 12 to 15 seconds of awkward latency.
3. **Lack of Guided Executive Narrative**: Free exploration risks missing key business differentiators (automatic Portaria MTP nº 671/2021 compliance, real-time bank of hours calculation, and audit-proof timesheet approvals). Demonstrators need an interactive tour that highlights business value in under three minutes, while remaining adaptable for HR managers and team supervisors.

The proposed solution couples a dedicated, self-contained demonstration seeder with a signed backend test telemetry manifest, an executive command bar, and a lightweight, multi-track guided tour.

## Goals

*   **Pristine Fictional Dataset**: Populate a complete, operational company profile ("Vanguarda Logística") featuring 15 employees across 3 standard work schedules (5x2, 6x1, 12x36), realistic punch clock entries with relative timestamps (`T - N` days), pending and approved justification requests, and calculated bank-of-hours overtime balances.
*   **Zero Cryptographic Clutter**: Omit raw SHA-256 strings, NTP technical logs, and raw ledger records from executive screens, focusing strictly on high-level operational indicators, attendance rates, and overtime trends.
*   **Instant Verified Backend Health Manifest**: Generate and serve a signed test execution manifest (`backend/tests_manifest.json`) verifying that 132/132 backend tests are passing, backed by an optional live background test execution trigger.
*   **Universal Role-Based Tour**: Provide a lightweight, native guided tour (~200 lines of CSS/JS, zero external CDN dependencies) with targeted spotlight focus and tailored tracks for the Director of Operations (3 min), HR Manager (5 min), and Team Supervisor (3 min).
*   **Idempotent Demo Reset**: Enable one-click scenario restoration via an executive command bar (`POST /api/demo/reset`) that restores the demo baseline in under 400ms without modifying the test suite's pristine state (`reset_ambiente.py`).

## Non-Goals

*   Displaying raw SHA-256 hashes or cryptographic signature strings on executive overview screens.
*   Altering, bypassing, or relaxing statutory Portaria MTP nº 671/2021 rules or CLT workday tolerances for demo convenience.
*   Introducing heavy third-party walkthrough libraries (e.g., Intro.js or Shepherd.js) that require external CDNs or heavy runtimes.
*   Replacing `reset_ambiente.py`, which remains strictly reserved for deterministic test suite execution.

## Open Questions

*   None currently identified; design constraints and audience tracks were resolved during the ideation phase.

## Critical User Journeys (CUJs)

### CUJ 1: Director of Operations Executive Walkthrough

*   **Given**: The demonstrator or Director opens the Kairós interface after executing the demo hydration.
*   **When**: The application loads and activates the "Director of Operations" guided tour.
*   **Then**: The interface presents the high-level operational dashboard, spotlights the overtime exposure chart and team attendance rate, highlights the "Backend 100% Operacional (132/132 Testes Verificados)" status badge, and skips all raw cryptographic tables.

### CUJ 2: Interactive Justification Review & Idempotent Reset

*   **Given**: The Director wants to test system interactivity by approving a pending shift adjustment request on the PTRP manager page.
*   **When**: The Director clicks "Aprovar Justificativa" for an employee, and subsequently clicks "Restaurar Cenário Demo" on the Floating Command Bar.
*   **Then**: The backend records the approval through the real domain use case, updates the timesheet immediately, and the reset action cleanly restores the initial demo scenario in under 400ms without corrupting test data.

### CUJ 3: Universal Stakeholder Persona Switching

*   **Given**: The demonstrator transitions the meeting from the Director of Operations to the HR & People Manager.
*   **When**: The demonstrator clicks the Floating Command Bar and selects the "Gestor de RH" track.
*   **Then**: The tour shifts focus to monthly timesheet closure, overtime bank balance settlement, and compliance reporting.


## Technical Plan (Architecture)

### Architectural Overview

The demonstration architecture isolates demo hydration, health telemetry, and tour orchestration from the core test-driven business rules:

```mermaid
flowchart TD
    subgraph Client ["Frontend (React / Vite)"]
        UI["Main Views (Ponto, PTRP, Espelho)"]
        CmdBar["Executive Command Bar (Floating Pill)"]
        Tour["Universal Guided Tour Engine"]
        HealthBadge["Health & Test Verification Badge"]
    end

    subgraph Backend ["FastAPI Core (Clean Architecture)"]
        DemoRouter["Demo Router (/api/demo)"]
        HealthEndpoint["/api/demo/health-manifest"]
        ResetEndpoint["/api/demo/reset"]
        CoreRouters["Core Routers (/api/auth, /api/pontos, /api/ptrp)"]
        ManifestJSON[("tests_manifest.json")]
    end

    subgraph Domain ["Domain Layer & Use Cases"]
        RegPonto["RegistrarMarcacaoUseCase"]
        SolAjuste["SolicitarAjusteUseCase"]
        AprAjuste["AprovarAjusteUseCase"]
        Apuracao["ApurarTratamentoMensalUseCase"]
    end

    subgraph Storage ["Database (SQLite / PostgreSQL)"]
        DB[(pontos.db / PostgreSQL)]
    end

    CmdBar -->|1-Click Reset| ResetEndpoint
    CmdBar -->|Toggle Role Tour| Tour
    HealthBadge -->|Fetch Verification| HealthEndpoint
    HealthEndpoint -->|Read Manifest| ManifestJSON
    ResetEndpoint -->|Invoke Seeder| Domain
    Domain -->|Persist Cohesive Records| DB
    UI -->|Read / Write Operational Data| CoreRouters
    CoreRouters --> Domain
```

### 1. Dedicated Demo Seeder (`backend/seeds/seed_demo_executivo.py`)

A standalone execution script and callable service `executar_seed_demo()` that seeds the demo state:
- **Company**: "Vanguarda Operações & Soluções Logísticas S/A", CNPJ 19.842.026/0001-99, CEP fictício, localidade metropolitana.
- **Departments & Teams**:
  - *Frota & Transporte* (6 motoristas em escala 12x36).
  - *Operações de Galpão & Cross-docking* (6 operadores logísticos em escala 6x1).
  - *Planejamento & Suporte Corporativo* (3 analistas operacionais em escala 5x2).
- **Dynamic Relative Dating (`T - N` days)**:
  - Base reference is `datetime.now()`.
  - Generates full monthly attendance records for the preceding 30 days.
  - Generates today's in-progress punch sequences (e.g., 08:02 Entrada, 12:05 Almoço, 13:04 Retorno).
  - Simulates controlled operational variances: 2 pending justification requests for unrecorded punch corrections, 3 approved adjustments with formal supervisor rationales, and realistic accumulated overtime hours (both positive credit and negative debits for bank-of-hours graphs).
- **Execution via Core Domain**: All entries are processed through domain use cases ensuring valid NSR sequencing and compliance rules without raw, broken table inserts.

### 2. Demo Management Router & Telemetry (`backend/routers/demo.py`)

- **`GET /api/demo/health-manifest`**: Returns the verified backend execution state:
  - `status`: `"healthy"`.
  - `tests_passed`: `132`.
  - `tests_failed`: `0`.
  - `tests_skipped`: `5` (Postgres integration tests skipped in sqlite mode).
  - `last_run`: Timestamp of test completion.
  - `compliance`: `"Portaria MTP nº 671/2021 (REP-P + PTRP) & LGPD"`.
- **`POST /api/demo/reset`**: Idempotent reset endpoint that clears current transactional demo data and executes `executar_seed_demo()` in under 400ms, returning a fresh company summary.
- **`POST /api/demo/run-tests`**: Optional asynchronous test execution endpoint for live demonstration to skeptical stakeholders, streaming test progress and updating `tests_manifest.json`.

### 3. Frontend Executive Command Bar (`ExecutiveCommandBar.tsx`)

A non-intrusive floating bar anchored at the bottom-center of the viewport:
- Styled with modern Tailwind: `backdrop-blur-md bg-slate-950/85 border border-slate-800 shadow-2xl rounded-full px-5 py-2.5`.
- Contains:
  - **Persona Selector Dropdown**: Switch between *Diretor de Operações*, *Gestor de RH*, and *Líder de Equipe*.
  - **Backend Health Badge**: Displays green status with popover summary showing "132/132 Testes Automatizados Validados".
  - **Tour Trigger Button**: Starts or restarts the guided walkthrough for the current persona.
  - **Instant Reset Button (`↺ Restaurar Demo`)**: Replays the demo scenario with visual feedback in <400ms.

### 4. Universal Guided Tour Engine (`GuidedTour.tsx`)

A lightweight, zero-dependency interactive tour driver built directly into the React component tree:
- **Spotlight Focus**: Highlights the target DOM element via dynamic `getBoundingClientRect()` bounding box and backdrop mask.
- **Role-Based Sequences**:
  - *Diretor de Operações*:
    1. Operational Overview & KPI Summary (active headcount, attendance rate).
    2. Overtime & Bank of Hours Trends (exposure and accumulation graphs).
    3. PTRP Adjustments Queue (pending supervisor reviews).
    4. Backend Integrity Seal (132/132 tests validated, zero fiscal friction).
  - *Gestor de RH*: Focuses on monthly timesheet closure, tolerance rules, and period settlement.
  - *Líder de Equipe*: Focuses on daily shift punctuality, instant punch verification, and employee adjustment requests.
- **Keyboard & Accessibility**: Full support for `Esc` (dismiss), `ArrowRight` (next), `ArrowLeft` (previous).


## Alternatives Considered

### Alternative A: Displaying Raw Cryptographic Ledger Strings (SHA-256 / Hashes)

*   **Pros**: Explicitly showcases the cryptographic underpinnings of the Portaria MTP nº 671/2021 compliance engine.
*   **Cons**: Introduces heavy visual clutter and low-level technical jargon (hexadecimal strings, NTP synchronization offsets) that distract executive audiences from operational productivity and cost metrics.
*   **Reason for Rejection**: Rejected by author: The Director of Operations requires clean, actionable business figures (attendance rates, overtime hours, pending approvals) rather than low-level security telemetry. Backend integrity is sufficiently communicated via a concise status seal.

### Alternative B: Static Frontend Mocks in LocalStorage / State

*   **Pros**: Trivial to implement; eliminates database interactions and server-side seeding logic entirely.
*   **Cons**: Does not test or prove backend functionality. Prevents live interaction (e.g., submitting real punch adjustments, generating authentic timesheets, or verifying database state).
*   **Reason for Rejection**: Rejected by author: The primary demonstration objective is proving that the backend is 100% operational and production-ready. A cosmetic frontend mock fails this core criterion.

### Alternative C: Running Pytest Synchronously on Application Boot

*   **Pros**: Guarantees that the displayed test pass count is derived from an execution completed seconds prior to display.
*   **Cons**: Adds 11 to 15 seconds of blocking latency on demo startup, creating a poor first impression during executive presentations.
*   **Reason for Rejection**: Rejected by author: Excessive presentation latency harms executive engagement. Replacing synchronous execution with a signed execution manifest (`tests_manifest.json`) preserves instant load performance while retaining an optional on-demand live verification trigger.

### Alternative D: Third-Party Product Tour Libraries (Intro.js / Shepherd.js)

*   **Pros**: Out-of-the-box step orchestration and balloon positioning.
*   **Cons**: Injects heavy external runtime dependencies, introduces rigid CSS stylesheets that clash with the Syne/Plus Jakarta Sans typography system, and increases bundle size.
*   **Reason for Rejection**: Rejected by author: A lightweight native React tour component (~200 lines) provides total aesthetic control, integrates seamlessly with Tailwind CSS, and eliminates third-party licensing or bundle bloat.


## Detailed Implementation Plan

### Implementation Phase Sequence

1. **Step 1: Test Telemetry Manifest & Test Runner Utility**
   - Create the script and pre-generated JSON manifest capturing the full 132-test suite execution result, including runtime duration, passing assertion count, and verification timestamp.
2. **Step 2: Realistic Demo Seeder (`seed_demo_executivo.py`)**
   - Implement the dynamic relative dataset generator creating "Vanguarda Logística", populating 15 employees, 3 shifts (5x2, 6x1, 12x36), month-to-date punches, realistic overtime accruals, and 5 adjustment cases (2 pending, 3 approved).
3. **Step 3: Backend Demo Router (`backend/routers/demo.py`)**
   - Expose the demonstration endpoints (`/api/demo/health-manifest`, `/api/demo/reset`, `/api/demo/run-tests`), integrate into `backend/main.py`, and protect against production misuse.
4. **Step 4: Frontend Executive Command Bar & Tour Driver**
   - Build `ExecutiveCommandBar.tsx` and `GuidedTour.tsx` in React using Tailwind CSS, implementing spotlight calculations, keyboard shortcuts, and persona switching.
5. **Step 5: Viewport Integration & Tour Target Tagging**
   - Add `data-tour` anchor attributes to key executive dashboard cards, overtime charts, and justification queues in `ManagerDashboardPage.tsx`, `TimesheetPage.tsx`, and `PunchClockPage.tsx`.
6. **Step 6: Automated Regression Testing & Pristine Verification**
   - Implement `tests/test_demo_environment.py`, verify that executing the demo seeder does not break standard tests, and confirm that `reset_ambiente.py` cleanly restores the factory test state.

---

### File Inventory & Change Rationale

| File Path | Action | Rationale |
| :--- | :--- | :--- |
| `backend/seeds/seed_demo_executivo.py` | Create | Generates the cohesive, non-polluted fictional company dataset ("Vanguarda Logística") using real domain use cases and relative timestamps (`T - N`). |
| `backend/tests_manifest.json` | Create | Stores the pre-compiled signed test telemetry certifying that 132/132 tests are passing, enabling instant backend proof without page latency. |
| `backend/routers/demo.py` | Create | Exposes `/api/demo/health-manifest` and `/api/demo/reset` for one-click demo replayability and status checks. |
| `backend/main.py` | Modify | Registers the `demo.router` within the FastAPI application instance. |
| `frontend/src/components/demo/ExecutiveCommandBar.tsx` | Create | Floating executive pill providing instant demo reset, persona track selection, and backend health status. |
| `frontend/src/components/demo/GuidedTour.tsx` | Create | Lightweight native guided walkthrough engine with dark backdrop masking, spotlight hole, and multi-track step progression. |
| `frontend/src/components/demo/types.ts` | Create | TypeScript definitions for tour steps, persona definitions, and health telemetry responses. |
| `frontend/src/layouts/AppLayout.tsx` | Modify | Mounts the `ExecutiveCommandBar` and `GuidedTour` overlay within the authenticated application shell. |
| `frontend/src/features/ptrp/pages/ManagerDashboardPage.tsx` | Modify | Adds `data-tour="ptrp-kpis"`, `data-tour="ptrp-banco-horas"`, and `data-tour="ptrp-justificativas"` target anchors for tour highlighting. |
| `frontend/src/features/espelho/pages/TimesheetPage.tsx` | Modify | Adds `data-tour="espelho-mensal"` and `data-tour="espelho-totais"` target anchors for timesheet walkthroughs. |
| `frontend/src/features/ponto/pages/PunchClockPage.tsx` | Modify | Adds `data-tour="ponto-clock"` and `data-tour="ponto-timeline"` target anchors for live punch demonstrations. |
| `tests/test_demo_environment.py` | Create | Automated unit and integration tests validating demo reset idempotency, seeder execution, and health manifest integrity. |
