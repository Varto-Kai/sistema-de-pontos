# Collapse Marcação Ingestion Seam (`rep_p` + `totens` + `biometria`)

*   **Author:** Varto-Kai
*   **Status:** Proposed
*   **Date:** 2026-11-23

--------------------------------------------------------------------------------

## Overview

The Totem de Autoatendimento module (`backend/domains/totens.py`) collects worker attendance punches (Marcações) through three flows under [ADR-007](../adr/ADR-007-totem-biometria-facial-server-side.md): Biometria Facial touchless recognition, PIN de Ponto fallback, and offline batch synchronization. Currently, all three flows bypass the public boundary of Domain 1 — Coleta REP-P (*Registrador Eletrônico de Ponto por Programa*, `backend/domains/rep_p.py`) and call its private helper `_gravar_ponto_core` directly, fabricating dummy password strings to satisfy the Web HTTP request model `RegistroPontoRequest` (just as `sincronizar_pontos_offline` passes `BatidaOfflineRequest` into `_gravar_ponto_core` via duck-typing).

This design collapses that fragile seam by exposing a single public, channel-agnostic Marcação ingestion entry point (`registrar_marcacao`) in `backend/domains/rep_p.py` that accepts server-verified authentication evidence, consolidating duplicated Totem de Autoatendimento orchestration in `backend/domains/totens.py`, fixing biometric score and audit alert accuracy, adding per-item attribution failure reporting to offline batch sync, establishing single-owner repository connection cleanup, and removing dead adapter scaffolding in `backend/adapters/biometria.py`.

## The Problem

Reaching across module boundaries into `_gravar_ponto_core` with `RegistroPontoRequest` forces Totem de Autoatendimento flows to simulate Web password authentication and creates four concrete reliability and compliance defects:

1.  **Fabricated Biometria Facial scores:** `rep_p.py` ignores the real cosine match score computed in `totens.py` and writes a hardcoded `0.98` to `reconhecimento_facial_score` whenever `foto_base64` is non-empty, while `Comprovante de Registro de Ponto` prints `"Autenticado (Match 98.4%)"` even on PIN de Ponto fallback audit photos and unverified Web/Mobile selfies.
2.  **False device alerts on shared kiosks:** Every worker's first Marcação at an admin-paired Totem de Autoatendimento (official collector code `tipo_coletor="05"` for *Totem Compartilhado*) triggers a `DISPOSITIVO_NOVO` audit alert because `rep_p.py` checks per-worker device history without recognizing server-authenticated shared kiosks (`X-Totem-Token`).
3.  **Duplicated orchestration and missed active check:** Branch resolution (where each physical `filial` is stored as an `empresa` record), collaborator lookup (matrícula, CPF, and digits-only CPF), PIN de Ponto verification, and response shaping are repeated across three Totem functions, while the Biometria Facial flow omits the `status_contratual` active-worker check enforced by PIN fallback and offline sync.
4.  **Silent item drops, unordered batch writes, and leaked connections:** `sincronizar_batidas_offline_totem_dominio` skips invalid or unauthenticated offline items with bare `continue` statements, returns `sucesso: True` with no failure list or `idempotency_key` error details, processes items without chronological sorting by `data_hora_marcacao` (risking out-of-order NSR — *Número Sequencial de Registro* — assignment), and lacks an outer `try/finally` block to close `rep_p_repo`. Meanwhile, `_gravar_ponto_core` closes `repo` before `registrar_invalidacao_folga` runs and single-punch Totem flows leak `rep_p_repo` whenever validation fails early.

Separately, `backend/adapters/biometria.py` carries `MockBiometriaAdapter(LocalBiometriaAdapter)`, a one-line subclass with zero callers anywhere in the repository.

## Goals

*   Expose one public, channel-agnostic Marcação ingestion function (`registrar_marcacao`) and internal command/evidence models in `backend/domains/rep_p.py`, removing all cross-module imports of `_gravar_ponto_core` and deleting all sentinel passwords (`"TOTEM_FALLBACK_PIN"`, `"TOTEM_BIOMETRIA_TOUCHLESS"`, `"TOTEM_OFFLINE_SYNC"`).
*   Accept and persist real Biometria Facial match scores (`reconhecimento_facial_score`) from `totens.py`, store `None` whenever no facial match ran (including PIN de Ponto fallback and Web/Mobile audit selfies), and render matching labels in `Comprovante de Registro de Ponto` and top-level responses on both initial writes and idempotent replays.
*   Suppress false `DISPOSITIVO_NOVO` alerts exclusively through server-attested device trust rather than client-supplied `tipo_coletor`, preventing spoofing on `/api/ponto/registrar`.
*   Consolidate branch (`empresa`) lookup, collaborator/PIN de Ponto authentication, uniform active-worker validation (`_validar_colaborador_ativo`), and single-punch response formatting in `backend/domains/totens.py`.
*   Enforce single-owner `rep_p_repo.fechar()` lifecycle in outer use cases (removing `repo.fechar()` from `registrar_marcacao`).
*   Upgrade `sincronizar_batidas_offline_totem_dominio` to sort items chronologically by `data_hora_marcacao` while preserving original 0-based indices, report per-item attribution failures in a sibling `falhas` list (`falhas: []` when empty) with closed `codigo_erro` codes while preserving `sucesso: True` and `detalhes` for succeeded records, and let unexpected infrastructure exceptions propagate as HTTP 500.
*   Delete the unused `MockBiometriaAdapter` class from `backend/adapters/biometria.py`.

## Non-Goals

*   Refactoring the frontend kiosk view `frontend/src/features/totem/pages/TotemKioskPage.tsx` or any frontend UI.
*   Introducing `SqlUnitOfWork` or `SqlRepositoryBase` across persistence repositories.
*   Altering Portaria MTP nº 671/2021 non-blocking Marcação behavior or `Portaria671AFD` (AFD — *Arquivo Fonte de Dados*) hash calculation.
*   Adding server-side Biometria Facial matching to Web/Mobile `/api/ponto/registrar` selfies.
*   Changing database table schemas or migrating `rep_p` to the `event_store` table (`marcacoes` already operates as an append-only NSR/SHA-256 ledger with zero `UPDATE`/`DELETE` mutations per [ADR-003](../adr/ADR-003-clean-architecture-dip-ports.md) and [ADR-006](../adr/ADR-006-event-sourcing-cqrs-core-transacional.md)).

## Open Questions

None — all open questions from [concepts_brief.md](../../concepts_brief.md) were resolved before drafting.

## Critical User Journeys (CUJs)

### CUJ 1: Totem Biometria Facial Touchless Marcação

*   **Given**: A collaborator has enrolled Biometria Facial embeddings, and a Totem de Autoatendimento is paired with a valid `X-Totem-Token` mapped to an `empresa` (filial).
*   **When**: The collaborator submits a live frame that passes Prova de Vida and matches with cosine similarity ≥ 0.85, retries the same request with an identical `idempotency_key`, or is inactive (`status_contratual` present and not `"ativo"`).
*   **Then**: If inactive, `totens.py` rejects the request with `HTTP 400` (`BusinessRuleError`) and closes `rep_p_repo`. If active, `totens.py` calls `rep_p.registrar_marcacao` with server-attested biometric evidence (`score_facial = round(maior_score, 4)`, `dispositivo_confiavel = True`). `rep_p.py` assigns the next sequential NSR, persists the actual `reconhecimento_facial_score` without raising `DISPOSITIVO_NOVO`, and returns a `Comprovante de Registro de Ponto` displaying the real rounded match percentage alongside matching top-level `score_facial` on both initial registration and idempotent replay.

### CUJ 2: Totem PIN de Ponto Fallback (Online) and Offline Batch Sync

*   **Given**: A paired Totem de Autoatendimento either submits an online fallback punch via `POST /api/totem/fallback-pin` or accumulates offline Marcações queued during network loss (containing out-of-order valid PIN de Ponto entries and invalid entries with unknown matrícula/CPF, inactive status, missing PIN, or wrong PIN).
*   **When**: The Totem submits `POST /api/totem/fallback-pin` or reconnects and calls `POST /api/totem/sincronizar`.
*   **Then**: Online fallback records the Marcação with `reconhecimento_facial_score = None`, `BIOMETRIA_FALLBACK_PIN`, no `DISPOSITIVO_NOVO`, and a `Comprovante de Registro de Ponto` stating an audit photo was recorded without biometric validation (when `foto_base64` is present), omitting top-level `score_facial`. During offline sync, `totens.py` sorts items chronologically while preserving original 0-based input indices, records valid items into `detalhes` (unchanged schema), records expected attribution failures in `falhas` (`index`, `idempotency_key`, `identificador`, `motivo`, `codigo_erro` from the closed 4-code set; `falhas: []` when none fail), preserves `sucesso: True`, lets transient infrastructure exceptions abort as HTTP 500 so the kiosk retains its queue, and closes `rep_p_repo` in `finally`.

### CUJ 3: Web/Mobile Marcação with Audit Selfie and Anti-Spoofing

*   **Given**: An authenticated collaborator on Web or Mobile submits a Marcação via `POST /api/ponto/registrar` or `POST /api/ponto/sincronizar` attaching `foto_base64` without server-side Biometria Facial matching, or attempts to pass `tipo_coletor="05"` with an unseen `device_id`.
*   **When**: `rep_p.py` validates password or offline HMAC credential and invokes `registrar_marcacao` with `score_facial = None` and `dispositivo_confiavel = False`.
*   **Then**: The Marcação persists `reconhecimento_facial_score = None`, still evaluates `verificar_dispositivo_conhecido` and emits `DISPOSITIVO_NOVO` even when `tipo_coletor="05"`, and issues a `Comprovante de Registro de Ponto` stating that an audit photo was recorded without biometric validation rather than claiming a fabricated `98.4%` facial match (including on idempotent retries).

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

The design separates HTTP transport contracts from the internal Marcação ingestion command so every collection channel authenticates the worker and station inside its own module ([ADR-002](../adr/ADR-002-arquitetura-monolito-modular.md)) before invoking one public ingestion entry point in `backend/domains/rep_p.py`.

```mermaid
flowchart LR
  WEB["Web / Mobile Online\nPOST /api/ponto/registrar"] -->|"verify password"| CMD["ComandoRegistroMarcacao\n+ EvidenciaAutenticacao"]
  OFF["Web / Mobile Offline\nPOST /api/ponto/sincronizar"] -->|"verify HMAC / password"| CMD
  TBIO["Totem Biometria Facial\nPOST /api/totem/reconhecer-e-registrar"] -->|"liveness + cosine >= 0.85\n+ status ativo + X-Totem-Token"| CMD
  TPIN["Totem PIN Fallback\nPOST /api/totem/fallback-pin"] -->|"PIN helper + X-Totem-Token"| CMD
  TOFF["Totem Offline Sync\nPOST /api/totem/sincronizar"] -->|"chrono sort + PIN helper\n+ isolate domain errors"| CMD
  CMD -->|"single public seam"| REP["rep_p.registrar_marcacao\n(NSR, SHA-256, Portaria 671, Comprovante)"]
  TOFF -. "attribution errors" .-> FAL["falhas: list of failed items"]
```

### 1. Public Marcação Ingestion Seam (`backend/domains/rep_p.py`)

*   **Transport vs. Domain Separation:** `RegistroPontoRequest` and `BatidaOfflineRequest` remain FastAPI input models for Web and Mobile endpoints, and `RegistrarPontoUseCase` remains intact as the DIP wrapper delegating to `registrar_ponto_online` ([ADR-003](../adr/ADR-003-clean-architecture-dip-ports.md)). Cross-module callers no longer construct `RegistroPontoRequest` or import `_gravar_ponto_core`.
*   **Authentication Evidence (`EvidenciaAutenticacao`):** Internal frozen `pydantic.BaseModel` (`model_config = ConfigDict(frozen=True)`) constructed only by server-side domain functions:
    *   `score_facial`: `Optional[float] = Field(default=None, ge=0.0, le=1.0)` (populated only with actual match similarity from Biometria Facial)
    *   `dispositivo_confiavel`: `bool = False` (`True` only when `totens.py` verified an active `X-Totem-Token`)
*   **Domain Command (`ComandoRegistroMarcacao`):** Channel-agnostic frozen `pydantic.BaseModel` carrying `tipo_coletor: str = "02"`, `indicador_conexao: str = "0"`, `latitude: Optional[float] = None`, `longitude: Optional[float] = None`, `precisao_gps: Optional[float] = 10.0`, `foto_base64: Optional[str] = None`, `data_hora_marcacao: Optional[str] = None`, `marcador_monotonico: Optional[str] = None`, `justificativa: Optional[str] = None`, `idempotency_key: Optional[str] = None`, `mock_location_detected: Optional[bool] = False`, `device_id: Optional[str] = None`, `alerta_extra: Optional[str] = None`, and `evidencia: EvidenciaAutenticacao`.
*   **Boundary Normalization:** `registrar_ponto_online` and `sincronizar_pontos_offline` verify worker credentials first, normalize `data_hora_marcacao = req.data_hora_marcacao or req.data_hora_custom` and `indicador_conexao` (`"1"` for offline batches, `req.indicador_conexao or "0"` for online), construct `ComandoRegistroMarcacao` (`dispositivo_confiavel=False`, `score_facial=None`), and invoke `registrar_marcacao`.
*   **Public Function (`registrar_marcacao`):** Replaces `_gravar_ponto_core` with signature `registrar_marcacao(repo: RepPRepositoryPort, colab: dict, empresa: dict, comando: ComandoRegistroMarcacao) -> dict`. Manages only the NSR transaction (`iniciar_transacao_nsr` / `confirmar_transacao` / `desfazer_transacao`) and **never** calls `repo.fechar()` (so `registrar_invalidacao_folga` executes on the open connection and callers own connection cleanup).

### 2. Truthful Biometric Scores, Idempotency Parity, and Device Trust

*   **Biometric Score Persistence & Return:** `registrar_marcacao` stores `comando.evidencia.score_facial` directly in `registro["reconhecimento_facial_score"]` instead of assigning `0.98` whenever `foto_base64` is present, and includes `"reconhecimento_facial_score"` in its return dictionary (carrying the persisted value on idempotency replay or `comando.evidencia.score_facial` on fresh insert).
*   **Comprovante Formatting (`_montar_comprovante`):** Accepts `score_facial: Optional[float] = None` instead of deriving biometric status from `tem_foto` alone:
    *   When `score_facial is not None`: formats `"Autenticado (Match <round(score_facial * 100, 1)>%)"`.
    *   When `score_facial is None` and `tem_foto` is true: formats `"Foto de auditoria registrada (sem validação biométrica)"`.
    *   Otherwise: formats `"Dispensado / Não utilizado"`.
*   **Idempotency Replay Parity:** When `buscar_marcacao_por_idempotency_key` returns an existing row, `registrar_marcacao` passes `existente.get("reconhecimento_facial_score")` both to `_montar_comprovante` and as `"reconhecimento_facial_score"` in the returned dict, so retries match the original write.
*   **Server-Attested `DISPOSITIVO_NOVO` Gating:** `verificar_dispositivo_conhecido` runs only when `comando.device_id` is non-empty and `comando.evidencia.dispositivo_confiavel` is `False`. Because `dispositivo_confiavel` is never exposed on HTTP DTOs, Web/Mobile callers passing `tipo_coletor="05"` cannot suppress `DISPOSITIVO_NOVO`.

### 3. Consolidated Totem Orchestration, Lifecycle, and Offline Batch Sync (`backend/domains/totens.py`)

*   **Shared Internal Helpers:**
    *   `_resolver_empresa_totem(totem, rep_p_repo, colab_repo) -> dict`: resolves `totem.get("empresa_id")` with fallback to `obter_empresa_padrao()`.
    *   `_validar_colaborador_ativo(colab: dict) -> None`: shared fail-open-on-null predicate (`if colab.get("status_contratual") and colab["status_contratual"].lower() != "ativo": raise BusinessRuleError("Colaborador inativo no sistema.")`) matching existing PIN fallback and offline sync behavior.
    *   `_autenticar_colaborador_pin(identificador, pin, colab_repo) -> tuple[dict, None]`: normalizes matrícula/CPF lookup (exact string, raw CPF, digits-only CPF), calls `_validar_colaborador_ativo`, verifies `pin_ponto_hash`, and raises typed `ResourceNotFoundError` or `BusinessRuleError` (annotated or mapped cleanly to `codigo_erro`).
    *   `_montar_resposta_totem(colab, res_core, mensagem) -> dict`: shared by the two single-punch Totem endpoints (`processar_fallback_pin_totem_dominio` and `processar_reconhecimento_e_registro_totem_dominio`), reading `res_core.get("reconhecimento_facial_score")` and including `"score_facial"` in the response dict **only** when non-`None`.
*   **Single-Owner Connection Cleanup:** All three Totem collection use cases (`processar_fallback_pin_totem_dominio`, `processar_reconhecimento_e_registro_totem_dominio`, and `sincronizar_batidas_offline_totem_dominio`) wrap execution in `try/finally: rep_p_repo.fechar()`, matching `registrar_ponto_online` and `sincronizar_pontos_offline`.
*   **Chronological Offline Sync with Closed Failure Taxonomy:**
    *   `sincronizar_batidas_offline_totem_dominio` captures original indices via `enumerate(req.batidas)` and sorts chronologically using `CalculationEngine.parse_iso_datetime(item.data_hora_marcacao)` inside a `(0, dt)` / `(1, item.data_hora_marcacao or "")` fallback key tuple so malformed or mixed-offset timestamps never crash the batch.
    *   Each item authenticates inside `try/except (ResourceNotFoundError, BusinessRuleError)`: succeeded items call `registrar_marcacao` (with `EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=True)` and `alerta_extra="BIOMETRIA_FALLBACK_PIN"`), append to `detalhes` (unchanged schema), and increment `sincronizadas`.
    *   Failed attribution checks append `{index: orig_idx, idempotency_key, identificador, motivo, codigo_erro}` to `falhas`, using the closed `codigo_erro` vocabulary: `COLABORADOR_NAO_ENCONTRADO`, `COLABORADOR_INATIVO`, `PIN_NAO_CADASTRADO`, `PIN_INCORRETO`.
    *   Unexpected infrastructure or programming exceptions from `registrar_marcacao` are **not** swallowed: they abort the batch and propagate as HTTP 500 (after `rep_p_repo.fechar()` in `finally`) so `TotemKioskPage.tsx` preserves its offline queue for retry.
    *   Top-level `sucesso` remains `True` on HTTP 200 (even when `sincronizadas == 0`), and `"falhas"` is always returned (`[]` when zero items fail).

### 4. Dead Adapter Removal (`backend/adapters/biometria.py`)

*   Remove `MockBiometriaAdapter(LocalBiometriaAdapter)` (lines 68–72), leaving `BiometriaFacialPort` and `LocalBiometriaAdapter` intact per [ADR-007](../adr/ADR-007-totem-biometria-facial-server-side.md).

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Security & Privacy:** Moving `dispositivo_confiavel` and `score_facial` onto server-constructed `EvidenciaAutenticacao` removes any HTTP attack surface for forging facial match scores or bypassing `DISPOSITIVO_NOVO` via `tipo_coletor="05"`. LGPD Art. 11 and Art. 62 CLT coordinate minimization inside `registrar_marcacao` remain unchanged.
*   **Backward Compatibility:** `POST /api/totem/sincronizar` keeps `sucesso`, `total_enviadas`, `sincronizadas`, and `detalhes` strictly backward-compatible for `TotemKioskPage.tsx`, adding `falhas` purely additively and propagating HTTP 500 on transient DB outages so the kiosk never purges retryable punches. Existing Web/Mobile endpoints (`/api/ponto/registrar`, `/api/ponto/sincronizar`) keep identical request schemas.
*   **Rollout & Rollback:** Pure in-process Python domain refactor requiring zero database migrations or environment variable changes; reversible by a single commit revert.

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Relax `RegistroPontoRequest.senha` and Add Internal Fields to the HTTP DTO

*   **Mechanism**: Make `RegistroPontoRequest.senha` optional (`Optional[str] = None`) and add `score_facial` and `dispositivo_confiavel` (or check `tipo_coletor == "05"`) directly inside `RegistroPontoRequest` and `_gravar_ponto_core`.
*   **Pros**: Minimal code diff; `totens.py` could continue passing `RegistroPontoRequest` without introducing `ComandoRegistroMarcacao`.
*   **Cons**: Exposes internal server-trust fields on the public OpenAPI contract of `POST /api/ponto/registrar`, allowing Web or Mobile callers to spoof biometric match scores or send `tipo_coletor = "05"` to suppress `DISPOSITIVO_NOVO` audit alerts; also leaves `BatidaOfflineRequest` duck-typing unresolved.
*   **Reason for Rejection**: Rejected by author: leaks internal trust flags into the public FastAPI OpenAPI contract of `POST /api/ponto/registrar` and allows HTTP clients to inject fake facial scores or bypass `DISPOSITIVO_NOVO`.

### Alternative B: Extract a Third Domain Module (`backend/domains/marcacao_ingestion.py`)

*   **Mechanism**: Move NSR locking, SHA-256 chaining, Portaria 671 passive audit checks, and receipt assembly out of `backend/domains/rep_p.py` into a new shared module imported by both `rep_p.py` and `totens.py`.
*   **Pros**: Creates a symmetric dependency graph where neither `rep_p.py` nor `totens.py` calls the other.
*   **Cons**: Introduces unnecessary file and import churn across domain modules and tests; `rep_p.py` is already designated as Domain 1 (Coleta REP-P) per [ADR-002](../adr/ADR-002-arquitetura-monolito-modular.md) and owns NSR sequencing, `Portaria671AFD`, and `RepPRepositoryPort`.
*   **Reason for Rejection**: Rejected by author: unnecessary file churn since `backend/domains/rep_p.py` already owns Domain 1 (Coleta REP-P), NSR sequencing, and `RepPRepositoryPort`.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. [`../../backend/domains/rep_p.py`](../../backend/domains/rep_p.py) (Modify)

*   **Type / Scope**: Python Domain Use Cases (`Coleta REP-P`)
*   **Proposed Changes**:
    *   Add `ConfigDict` from `pydantic` and define frozen `BaseModel` classes `EvidenciaAutenticacao` (`score_facial: Optional[float] = Field(default=None, ge=0.0, le=1.0)`, `dispositivo_confiavel: bool = False`) and `ComandoRegistroMarcacao` (`tipo_coletor: str = "02"`, `indicador_conexao: str = "0"`, `latitude: Optional[float] = None`, `longitude: Optional[float] = None`, `precisao_gps: Optional[float] = 10.0`, `foto_base64: Optional[str] = None`, `data_hora_marcacao: Optional[str] = None`, `marcador_monotonico: Optional[str] = None`, `justificativa: Optional[str] = None`, `idempotency_key: Optional[str] = None`, `mock_location_detected: Optional[bool] = False`, `device_id: Optional[str] = None`, `alerta_extra: Optional[str] = None`, `evidencia: EvidenciaAutenticacao`).
    *   Replace private `_gravar_ponto_core` with public `registrar_marcacao(repo: RepPRepositoryPort, colab: dict, empresa: dict, comando: ComandoRegistroMarcacao) -> dict`; remove `repo.fechar()` from `registrar_marcacao` so callers own connection cleanup and `registrar_invalidacao_folga` runs on the open connection.
    *   Update `_montar_comprovante` to accept `score_facial: Optional[float] = None` and render `"Autenticado (Match <round(score_facial * 100, 1)>%)"` when `score_facial is not None`, `"Foto de auditoria registrada (sem validação biométrica)"` when `tem_foto` is true without a score, or `"Dispensado / Não utilizado"` otherwise.
    *   Pass `existente.get("reconhecimento_facial_score")` into `_montar_comprovante` and return `"reconhecimento_facial_score"` in `registrar_marcacao`'s output on both idempotency replay and fresh inserts.
    *   Gate `verificar_dispositivo_conhecido` on `comando.device_id and not comando.evidencia.dispositivo_confiavel` so server-authenticated shared kiosks suppress false `DISPOSITIVO_NOVO` alerts while HTTP `tipo_coletor="05"` spoofing remains blocked.
    *   Persist `comando.evidencia.score_facial` directly into `registro["reconhecimento_facial_score"]` instead of hardcoding `0.98` when `foto_base64` is non-empty.
    *   Update `registrar_ponto_online` and `sincronizar_pontos_offline` to normalize `data_hora_marcacao = req.data_hora_marcacao or req.data_hora_custom` and `indicador_conexao`, construct `ComandoRegistroMarcacao` (`dispositivo_confiavel=False`, `score_facial=None`), and invoke `registrar_marcacao` inside their existing `try/finally: repo.fechar()`.
*   **Rationale**: Eliminates the private seam leak and sentinel passwords, fixes fabricated biometric scores, idempotency receipt drift, post-close `registrar_invalidacao_folga`, and false shared-kiosk device alerts while preserving `RegistrarPontoUseCase` and ADR-003 DIP isolation.

#### 2. [`../../backend/domains/totens.py`](../../backend/domains/totens.py) (Modify)

*   **Type / Scope**: Python Domain Use Cases (`Totens & Autoatendimento`)
*   **Proposed Changes**:
    *   Replace imports of `RegistroPontoRequest` and `_gravar_ponto_core` with `ComandoRegistroMarcacao`, `EvidenciaAutenticacao`, and `registrar_marcacao` from `.rep_p`, and import `CalculationEngine` from `..calculation_engine`.
    *   Remove all three sentinel passwords (`"TOTEM_FALLBACK_PIN"`, `"TOTEM_BIOMETRIA_TOUCHLESS"`, `"TOTEM_OFFLINE_SYNC"`).
    *   Extract shared internal helpers:
        *   `_resolver_empresa_totem(totem, rep_p_repo, colab_repo) -> dict` for `empresa` (filial) lookup with fallback to `obter_empresa_padrao()`.
        *   `_validar_colaborador_ativo(colab: dict) -> None` enforcing the uniform null-tolerant active-status predicate.
        *   `_autenticar_colaborador_pin(identificador, pin, colab_repo) -> dict` for normalized matrícula/CPF lookup, `_validar_colaborador_ativo`, and `pin_ponto_hash` verification (mapping or annotating `COLABORADOR_NAO_ENCONTRADO`, `COLABORADOR_INATIVO`, `PIN_NAO_CADASTRADO`, `PIN_INCORRETO`).
        *   `_montar_resposta_totem(colab, res_core, mensagem) -> dict` for the two single-punch Totem endpoints, reading `score_facial` from `res_core.get("reconhecimento_facial_score")` and omitting `"score_facial"` when `None`.
    *   Wrap all three collection use cases (`processar_fallback_pin_totem_dominio`, `processar_reconhecimento_e_registro_totem_dominio`, `sincronizar_batidas_offline_totem_dominio`) in `try/finally: rep_p_repo.fechar()`.
    *   In `processar_fallback_pin_totem_dominio`: call `_resolver_empresa_totem`, `_autenticar_colaborador_pin`, and `registrar_marcacao` with `EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=True)` and `alerta_extra="BIOMETRIA_FALLBACK_PIN"`.
    *   In `processar_reconhecimento_e_registro_totem_dominio`: call `_validar_colaborador_ativo(colab)` right after `buscar_colaborador_detalhe`, then invoke `registrar_marcacao` with `EvidenciaAutenticacao(score_facial=round(maior_score, 4), dispositivo_confiavel=True)` and format via `_montar_resposta_totem`.
    *   In `sincronizar_batidas_offline_totem_dominio`: enumerate `req.batidas` before sorting chronologically via `CalculationEngine.parse_iso_datetime` with `(0, dt)` / `(1, raw_str)` fallback; isolate only `(ResourceNotFoundError, BusinessRuleError)` per item into `falhas` (`index` = original 0-based index, `idempotency_key`, `identificador`, `motivo`, closed `codigo_erro`); call `registrar_marcacao` with `EvidenciaAutenticacao(score_facial=None, dispositivo_confiavel=True)`, `indicador_conexao="1"`, and `alerta_extra="BIOMETRIA_FALLBACK_PIN"`; append valid entries to `detalhes` (unchanged schema); return `sucesso: True` and `falhas: []` when empty while letting unexpected infrastructure exceptions propagate as HTTP 500.
*   **Rationale**: Removes cross-flow duplication, enforces uniform active-worker guards and connection cleanup, guarantees idempotent replay score parity, ensures safe chronological NSR ordering, and exposes per-item attribution failures without breaking `TotemKioskPage.tsx`.

#### 3. [`../../backend/adapters/biometria.py`](../../backend/adapters/biometria.py) (Modify)

*   **Type / Scope**: Python Infrastructure Adapter (`BiometriaFacialPort`)
*   **Proposed Changes**: Delete the unused one-line `MockBiometriaAdapter(LocalBiometriaAdapter)` subclass (lines 68–72), keeping `LocalBiometriaAdapter` intact.
*   **Rationale**: Passes the deletion test ("one adapter = hypothetical seam" with `LocalBiometriaAdapter` satisfying `BiometriaFacialPort` per ADR-007) and removes dead code with zero callers.

#### 4. [`../../tests/test_ticket_27_coleta_totem_pin_fallback.py`](../../tests/test_ticket_27_coleta_totem_pin_fallback.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Assert that PIN de Ponto fallback Marcações store `reconhecimento_facial_score is None` in `marcacoes`, omit `DISPOSITIVO_NOVO` from `alerta_auditoria`, omit `"score_facial"` from the JSON response, and format `comprovante["reconhecimento_facial"]` as `"Foto de auditoria registrada (sem validação biométrica)"` when `foto_base64` is supplied.
*   **Rationale**: Verifies removal of fabricated `0.98` / `98.4%` scores and false shared-kiosk alerts on PIN fallback.

#### 5. [`../../tests/test_ticket_28_reconhecimento_facial_touchless.py`](../../tests/test_ticket_28_reconhecimento_facial_touchless.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Assert that Biometria Facial touchless Marcações persist the actual match score returned by `BiometriaFacialPort` (rather than hardcoded `0.98`), reflect that percentage in `comprovante["reconhecimento_facial"]`, omit `DISPOSITIVO_NOVO`, preserve matching `score_facial` and `comprovante["reconhecimento_facial"]` on idempotent retry with the same `idempotency_key`, and reject an inactive collaborator (`status_contratual != "ativo"`) with `HTTP 400` (`BusinessRuleError`).
*   **Rationale**: Verifies end-to-end persistence of real facial match scores, idempotent replay parity, and inactive-collaborator enforcement.

#### 6. [`../../tests/test_ticket_29_totem_contingencia_offline.py`](../../tests/test_ticket_29_totem_contingencia_offline.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Add assertions covering out-of-order and malformed timestamps (verifying chronological NSR ordering without batch crash), mixed batches containing invalid items (unknown matrícula/CPF, inactive collaborator, missing PIN, wrong PIN) checking `sucesso is True`, `sincronizadas`, unchanged `detalhes` containing only valid items, original 0-based `index` and closed `codigo_erro` in `falhas`, `falhas == []` on all-valid batches, and no `DISPOSITIVO_NOVO` alert emitted.
*   **Rationale**: Validates additive failure visibility, original-index correlation, and chronological NSR safety in Totem offline sync without breaking existing contract fields.

#### 7. [`../../tests/test_ticket_30_auditoria_visual_comprovante_digital.py`](../../tests/test_ticket_30_auditoria_visual_comprovante_digital.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Confirm `reconhecimento_facial_score` on visual audit matches the actual facial match score (>= 0.85) and add a check confirming a PIN fallback audit photo reports `reconhecimento_facial_score is None`.
*   **Rationale**: Guarantees visual audit endpoints surface real biometric confidence rather than hardcoded placeholders.

#### 8. [`../../tests/test_ticket_01_rep_p_idempotency.py`](../../tests/test_ticket_01_rep_p_idempotency.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Add assertions verifying that Web/Mobile Marcações with `foto_base64` store `reconhecimento_facial_score is None` with `"Foto de auditoria registrada (sem validação biométrica)"`, and that idempotent replays preserve the original `reconhecimento_facial` label and `reconhecimento_facial_score`.
*   **Rationale**: Protects receipt parity on idempotent retries and prevents regression to hardcoded `0.98` / `98.4%` scores on Web/Mobile selfies.

#### 9. [`../../tests/test_ticket_07_antifraud_isencao_lgpd.py`](../../tests/test_ticket_07_antifraud_isencao_lgpd.py) (Modify)

*   **Type / Scope**: Integration Test Suite
*   **Proposed Changes**: Add an anti-spoofing assertion posting `tipo_coletor="05"` with an unseen `device_id` to `POST /api/ponto/registrar` and verifying that `DISPOSITIVO_NOVO` is still emitted in `alerta_auditoria`.
*   **Rationale**: Verifies that client-supplied `tipo_coletor="05"` cannot bypass server-attested device trust.

### Verification Plan

*   **Pre-Implementation Blast-Radius Audit**: Run `git grep` across `tests/` and `frontend/src/` for `0.98`, `98.4%`, `reconhecimento_facial`, and `/api/totem/sincronizar` before editing `rep_p.py` to confirm no other consumers depend on the legacy hardcoded score or string.
*   **Full Unit & Integration Suite**: Run `pytest` across all tests in `tests/` (specifically verifying `test_ticket_01_rep_p_idempotency.py`, `test_ticket_07_antifraud_isencao_lgpd.py`, `test_ticket_10_clean_architecture_dip.py`, and `test_ticket_25` through `test_ticket_30`).
*   **Static Dependency Rule Check**: Confirm `test_clean_architecture_dependency_rule_ast` passes on `backend/domains/rep_p.py`.
*   **Dead Symbol & Sentinel Audit**: Run `git grep` across `backend/` and `tests/` to verify zero remaining references to `_gravar_ponto_core`, `MockBiometriaAdapter`, `TOTEM_FALLBACK_PIN`, `TOTEM_BIOMETRIA_TOUCHLESS`, `TOTEM_OFFLINE_SYNC`, and `"98.4%"`.
*   **Database Cleanliness**: Run `python reset_ambiente.py` after validation to keep `pontos.db` clean.

--------------------------------------------------------------------------------

*Drafted with EGM*
