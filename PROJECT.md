# Project: Kairós Frontend Reconstruction & FastAPI Integration

## Architecture
- **Frontend Stack**: Vite 6 + React 19 + TypeScript 5.7 + Tailwind CSS v4 (`@tailwindcss/vite`) + Lucide React + TanStack Query v5 + Zustand v5.
- **Design Tokens**: Defined in `AGENTS.md` and `frontend/src/index.css` via `@theme` (Fonts: `Syne`, `Plus Jakarta Sans`, `Chivo`, `DM Mono`; Palette: `#FF4800`, `#FF671C`, `#141CC9`, `#5646CE`, `#46C655`, `#E95095`; Cards: `rounded-2xl` with subtle mesh radial gradients and dark mode support).
- **Backend Stack**: Python FastAPI (28 endpoints across `auth_lgpd`, `rep_p`, `ptrp`, `fiscal`), SQLite `pontos.db`, served via `run.py` at `http://localhost:8000`.
- **Static Assets Serving**: `backend/main.py` mounts `frontend/dist` on `/` after API routes `/api/...`.
- **Dual Track Organization**:
  - **E2E Testing Track**: Autonomous opaque-box test runner validating Tiers 1-4 against user requirements, publishing `TEST_READY.md`.
  - **Implementation Track**: 5 sequential milestones (M1 to M5) building modules, culminating in 100% E2E test pass and Tier 5 adversarial hardening.

---

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | TS Compilation Fixes | Fix 6 TypeScript compiler errors (`offline-crypto.ts`, `AuditCompliancePage.tsx`, `TimesheetPage.tsx`, `ManagerDashboardPage.tsx`) | M1 | Survey 3 |
| 2 | RBAC Route Protection | Protect routes in React Router (`/dashboard`, `/ponto`, `/ptrp`, `/espelho`, `/admin`) based on user role | M1 | Survey 2, 3 / R5 |
| 3 | Dynamic Navigation | Filter sidebar/header navigation items so Colaborador only sees authorized links | M1 | Survey 3 / R5 |
| 4 | 4 Circular SVG Donuts | Render Jornada Hoje, Etapas Dia 4/4, Tolerância Art. 58, Fé Pública 100% REP-P ($r=32$, $C=201$, `stroke-dasharray="201"`) | M2 | Survey 1 / R2 |
| 5 | Weekly Hours Bar Chart | 7-column bar chart with Wednesday/Today highlighted in `#FF4800` with glow | M2 | Survey 1 / R2 |
| 6 | Interactive Calendar | Monthly calendar showing marks, holidays, DSR, and status | M2 | Survey 1 / R2 |
| 7 | Recent Punch History | Dynamic list of last markings with status badges and worked time diff | M2 | Survey 1, 2 / R2 |
| 8 | Colaborador Profile Card | Card showing employee name, role, registration, and active shift | M3 | Survey 1 / R1 |
| 9 | 200m GPS Perimeter Radar | Geofence visualizer centered at headquarters (`-23.561414, -46.655881`) with 200m radius status | M3 | Survey 1, 2 / R1 |
| 10 | Portaria 671 Collectors | Selector for collectors 01-App, 02-Web, 03-Desk | M3 | Survey 1, 2 / R1 |
| 11 | NTP Digital Clock | Real-time digital clock synchronized with server NTP indicator | M3 | Survey 1, 2 / R1 |
| 12 | 4 Daily Stage Chips | Chips for 1. Entrada, 2. Intervalo, 3. Retorno, 4. Saída with state transitions | M3 | Survey 1 / R1 |
| 13 | Password Confirmation | Password validation input with non-repudiation for punch submission | M3 | Survey 1, 2 / R1 |
| 14 | Offline Contingency | Signed offline credential (HMAC-SHA256), local queue, and batch sync (`/api/ponto/sincronizar`) | M3 | Survey 1, 2, 3 / R1 |
| 15 | Manager Metric Cards | 4 KPI cards (Ajustes Pendentes, Saldo Positivo, Saldo Devedor, Cadeia SHA-256) | M4 | Survey 1 / R3 |
| 16 | Hours Bank Breakdown | Consolidated summary card of hours bank (positivo, negativo, regular) | M4 | Survey 1, 2 / R3 |
| 17 | Team Presence & Scales | Real-time presence table with scales (`5x2`, `12x36`) and status | M4 | Survey 1, 2 / R3 |
| 18 | PTRP Daily Sheet | Daily demonstrative table with occurrences and status badges | M4 | Survey 1, 2 / R4 |
| 19 | Adjustment Actions | Modal/actions to approve or reject punch adjustments (`POST /api/ajustes/{id}/acao`) | M4 | Survey 1, 2 / R4 |
| 20 | REP-P Tipo 7 Ledger | Immutable raw markings ledger table with 9-digit NSRs and SHA-256 hashes | M4 | Survey 1, 2 / R4 |
| 21 | Fiscal Receipt Modal | Modal rendering formal fiscal punch receipt per Portaria 671 Art. 79 | M4 | Survey 1, 2 / R4 |
| 22 | Production Build & Dist | Vite build emitting to `frontend/dist` and verified served by `run.py` at `http://localhost:8000` | M5 | Survey 2, 3 / R6 |
| 23 | E2E Test Suite Pass | 100% pass of requirement-driven E2E tests (Tiers 1-4) | M5 | R6 / Dual Track |
| 24 | Adversarial Hardening | Tier 5 adversarial testing of edge cases, offline sync, and integrity | M5 | Dual Track |
| 25 | Git Governance & Pristine DB | Issues created in `Varto-Kai/sistema-de-pontos`, atomic commits with `closes #XX`, `reset_ambiente.py` | M5 | R7 / AGENTS.md |

---

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Foundation, Type Fixes & RBAC Routing | Fix 6 TS errors, unblock `npm run build`, setup React Router guards for Colaborador vs Gestor/Admin, dynamic navigation | none | DONE (commit 3442de5, issue #57) |
| M2 | Colaborador Overview & Indicadores | Implement `ColaboradorDashboardPage.tsx` with 4 SVG donuts ($r=32$, $C=201$), weekly bar chart, mini-calendar, and recent markings feed | M1 | DONE (commit 8e116e1, issue #58) |
| M3 | Terminal de Ponto & Portaria 671 | Implement `PunchClockPage.tsx` with 200m GPS perimeter radar, 671 collectors selector (01, 02, 03), NTP clock, 4 stage chips, password confirmation, and signed offline queue | M1 | DONE (commit 15bec27, issue #59) |
| M4 | Painel do Gestor & PTRP Compliance | Implement enhanced `ManagerDashboardPage.tsx` / `PTRPPage.tsx` with 4 KPI cards, hours bank breakdown, team presence, daily sheet, adjustment actions, and REP-P Tipo 7 ledger with SHA-256 receipts | M1 | DONE (issue #60) |
| M5 | Final E2E Acceptance & Adversarial Hardening | Phase 1: Pass 100% E2E test suite (Tiers 1-4). Phase 2: Tier 5 adversarial hardening. Production build verification and Git governance / reset DB | M2, M3, M4, TEST_READY | PLANNED |

---

## Interface Contracts

### Auth & RBAC State Contract (`src/core/auth/`)
```typescript
export type UserRole = 'colaborador' | 'gestor' | 'admin';

export interface UserSession {
  id: number;
  nome: string;
  email: string;
  role: UserRole;
  colaborador_id?: number | null;
  termo_lgpd_aceito?: boolean;
}

export const ROUTE_ROLES: Record<string, UserRole[]> = {
  '/': ['colaborador', 'gestor', 'admin'],
  '/dashboard': ['colaborador'],
  '/ponto': ['colaborador', 'gestor', 'admin'],
  '/ptrp': ['gestor', 'admin'],
  '/espelho': ['gestor', 'admin'],
  '/admin': ['admin'],
};
```

### Donut Ring Mathematical Contract (`src/components/charts/DonutRing.tsx`)
```typescript
export interface DonutRingProps {
  label: string;
  sublabel: string;
  valueText: string;
  progressPercent: number; // 0 to 100
  color: string; // e.g. '#FF4800', '#46C655', '#5646CE', '#141CC9'
  trackColor: string;
  size?: number; // default 80 (radius 32, circumference 201)
}
// Circumference = 2 * PI * 32 ~= 201.06 px
// StrokeDashoffset = 201 * (1 - (progressPercent / 100))
```

### Punch Request Contract (`src/features/ponto/`)
```typescript
export interface RegistroPontoRequest {
  colaborador_id: number;
  tipo_marcador: '01' | '02' | '03'; // 01-App, 02-Web, 03-Desk
  senha: string; // Personal non-repudiation password
  latitude?: number;
  longitude?: number;
  precisao_gps?: number;
  foto_simulada_base64?: string;
}
```

### Offline Contingency Contract (`src/core/offline/`)
```typescript
export interface OfflinePontoItem {
  id_requisicao: string; // UUID v4
  sequencial_offline: number; // Monotonic sequence
  colaborador_id: number;
  tipo_marcador: '01' | '02' | '03';
  data_hora_coleta: string; // ISO 8601 UTC
  hmac_assinatura: string; // HMAC-SHA256 signature
  versao_credencial: string;
}
```

---

## Code Layout
```
frontend/
├── src/
│   ├── components/
│   │   ├── charts/
│   │   │   ├── DonutRing.tsx            # SVG Donut Component (r=32, C=201)
│   │   │   └── WeeklyBarChart.tsx       # 7-column hours chart
│   │   ├── calendar/
│   │   │   └── InteractiveCalendar.tsx  # Month calendar with marks
│   │   └── ui/                          # Card, Badge, Button, Modal
│   ├── core/
│   │   ├── auth/                        # RBAC, AuthStore, ProtectedRoute
│   │   ├── offline/                     # offline-crypto.ts, queue-store.ts
│   │   └── theme/                       # Dark/light theme store
│   ├── features/
│   │   ├── dashboard/
│   │   │   └── ColaboradorDashboardPage.tsx  # R2: Colaborador Overview
│   │   ├── ponto/
│   │   │   ├── components/
│   │   │   │   ├── GeofenceMap.tsx           # GPS 200m perimeter visualizer
│   │   │   │   ├── CollectorSelector.tsx     # 01-App, 02-Web, 03-Desk
│   │   │   │   ├── StageChips.tsx            # 4 daily stages
│   │   │   │   └── PasswordModal.tsx         # Non-repudiation confirmation
│   │   │   └── PunchClockPage.tsx            # R1: Terminal de Ponto
│   │   ├── ptrp/
│   │   │   ├── components/
│   │   │   │   ├── TeamPresenceTable.tsx     # Real-time team presence & schedules
│   │   │   │   ├── HoursBankSummary.tsx      # Hours bank breakdown
│   │   │   │   ├── DailySheetTable.tsx       # PTRP daily sheet & adjustments
│   │   │   │   ├── Tipo7LedgerTable.tsx      # REP-P Tipo 7 ledger with SHA-256
│   │   │   │   └── ReceiptModal.tsx          # Portaria 671 receipt viewer
│   │   │   └── ManagerDashboardPage.tsx      # R3, R4: Gestor Overview & PTRP
│   │   └── espelho/
│   │       └── TimesheetPage.tsx             # Espelho de Ponto & signatures
│   └── App.tsx                               # Router configuration with RBAC
backend/                                      # Preserved 100%
tests/e2e/                                    # Opaque-box E2E test suite (Dual Track)
```

