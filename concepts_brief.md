# Executive Showcase & Universal Guided Tour (Kairós)

* **Author:** Varto-Kai
* **Date:** 2026-11-11

## Overview

This feature provides a dedicated, pristine executive demonstration environment for the Director of Operations and external corporate stakeholders. It addresses three requirements:
1. Operational clarity without visual or data clutter: populates a realistic, clean fictional logistics enterprise ("Vanguarda Operações & Soluções Logísticas S/A") with coherent schedules, real-time punch-clock entries, pending and approved justifications, and calculated overtime bank balances.
2. Verified backend integrity without low-level noise: visual confirmation that the backend is 100% operational (132/132 automated test suite passing and compliance with Portaria MTP nº 671/2021) without exposing raw cryptographic hashes or audit strings on executive screens.
3. Universal, role-based interactive guided tour: an adaptable walkthrough supporting multiple audiences (Director of Operations, HR Manager, and Team Leads) with instant one-click scenario replayability.

## Analysis

Across the multi-lens review and user steering, the analysis established the following constraints and architectural patterns:

1. **Simplicity First (Stripping Low-Level Cryptographic Noise):**
   - *Adjustment:* Raw SHA-256 hashes, NTP technical timestamps, and internal audit ledger strings are omitted from executive viewports.
   - *Result:* Focus stays purely on operational indicators: bank-of-hours overtime accumulation, team attendance, pending/resolved adjustments, and timesheet clarity. Backend health is shown through a concise verification badge ("Backend 100% Operacional • 132/132 Testes Verificados").

2. **State Isolation vs. Deterministic Test Suites (Pristine vs. Demo):**
   - *Conflict:* Test automation requires a deterministic, clean-slate state (`reset_ambiente.py`), whereas an executive pitch requires a rich, realistic dataset.
   - *Resolution:* Keep `reset_ambiente.py` unchanged as the sole authority for CI/CD and automated testing. Introduce a dedicated seeder (`backend/seeds/seed_demo_executivo.py`) and a sandboxed reset capability (`POST /api/demo/reset`) that hydrates the demo company without mutating the test baseline.

3. **Temporal Staleness in Mock Data (Dynamic Relative Timestamps):**
   - *Risk:* Hardcoded historical timestamps make dashboards look abandoned or break bank-of-hours calculation in the current month.
   - *Resolution:* All demo records use dynamic offsets relative to execution time (`T - N` days). Today's schedule exhibits live punches in progress; the current pay period displays pending and approved adjustments and calculated monthly overtime.

4. **Backend Health Verification Latency vs. Credibility (TRIZ Separation Principle):**
   - *Conflict:* Executing 132 automated tests live on page load introduces 11 to 15 seconds of latency, while a static mock lacks technical credibility.
   - *Resolution:* Generate a signed execution telemetry manifest (`backend/tests_manifest.json`) capturing test run timestamp, total execution time, passing count (132/132), and commit reference. Provide an optional live background test trigger for stakeholders who want to inspect assertions running live.

5. **Universal Onboarding Architecture:**
   - *Architecture:* Lightweight native guided tour (~200 lines of CSS/JS, zero external CDN dependencies) featuring targeted spotlights and role-specific tracks:
     - Track 1: Director of Operations (3 min) — Overtime trends, operational bottlenecks, pending approvals, and backend health status.
     - Track 2: HR & People Operations (5 min) — Competency closure, PTRP justification workflows, monthly timesheet mirrors.
     - Track 3: Team Lead / Gestor (3 min) — Day-to-day shift oversight, team punctuality, quick punch approval.

## Goals vs. Non-Goals

* **In-Scope Goals:**
  - Dedicated executable seeder (`backend/seeds/seed_demo_executivo.py`) generating "Vanguarda Logística" with 15 employees, 3 operational shifts (5x2, 6x1, 12x36), and realistic operational data.
  - Calculation of real records using core domain use cases (`RegistrarMarcacaoUseCase`, `SolicitarAjusteUseCase`, `AprovarAjusteUseCase`).
  - Signed backend integrity manifest and concise telemetry drawer displaying 132/132 test verification.
  - Floating Executive Command Bar (`backdrop-blur-md` floating badge) with persona switching and one-click demo reset.
  - Multi-track guided onboarding tour with spotlights, clean tooltips, and keyboard navigation.

* **Out-of-Scope Non-Goals:**
  - Displaying raw SHA-256 hashes or cryptographic signature strings on executive screens.
  - Modifying or loosening core Portaria 671/2021 fiscal validation rules for demo purposes.
  - Heavy third-party product tour libraries (e.g. Intro.js, Shepherd.js) that inject tracking scripts or bulky CSS.

## Alternatives Weighed

- **Alternative 1: Displaying raw cryptographic hashes to prove backend security:**
  - *Technical rejection:* Rejected by author. Low-level cryptographic hashes clutter the interface and distract the Director of Operations from business and operational efficiency metrics.
- **Alternative 2: Static mock data in frontend state / LocalStorage:**
  - *Technical rejection:* Rejected because the primary objective is to prove the backend is 100% operational and calculating real overtime, fiscal hashes, and database relations. A frontend-only mock invalidates the backend demonstration.
- **Alternative 3: Running pytest synchronously on every demo page load:**
  - *Technical rejection:* Rejected due to a 12-second latency spike that interrupts executive flow. Replaced by a pre-computed verified test manifest with an on-demand live run option.

## Key Decisions & Staging for Next Steps

1. Create GitHub Issue `TASK-052` linking this specification to project tracking.
2. Implement `backend/seeds/seed_demo_executivo.py` using real domain services.
3. Build the backend test manifest generator and the `/api/demo` endpoint group.
4. Integrate the Floating Command Bar and lightweight guided tour into the frontend layout.
5. Validate full roundtrip: pristine reset (`reset_ambiente.py`) -> test suite -> demo hydration -> interactive tour -> clean reset.
