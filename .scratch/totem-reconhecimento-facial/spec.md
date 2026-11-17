---
status: ready-for-agent
---

# Especificação: Frota de Totens com Reconhecimento Facial e Gestão Multi-Filiais

## Problem Statement

O Departamento Pessoal (DP) e os colaboradores enfrentam lentidão, atrito operacional e aglomerações nas entradas e trocas de turno da matriz e das várias filiais da empresa. Atualmente, o registro de ponto eletrônico exige que o trabalhador faça login individual com e-mail e senha em um computador ou em seu próprio celular. 

Em ambientes industriais, operacionais e de portaria, esse modelo individual é lento e inviável. O DP necessita de uma solução baseada em tablets instalados nas portarias de cada filial (terminais de autoatendimento / totens), onde o colaborador simplesmente se posicione em frente à câmera, tenha seu rosto reconhecido e seu ponto registrado imediatamente em menos de 2 segundos, sem necessidade de digitação de login ou senhas. 

Adicionalmente, a empresa possui múltiplas filiais distribuídas geograficamente, necessitando de controle centralizado da frota de tablets, rastreabilidade fiscal de qual unidade a marcação ocorreu, suporte à mobilidade de colaboradores entre filiais, conformidade estrita com a Portaria MTP nº 671/2021 (garantindo que o trabalhador jamais seja impedido de bater ponto caso a biometria falhe), proteção contra fraudes por apresentação de fotos estáticas (*anti-spoofing*) e conformidade com a LGPD (Art. 11) para proteção de dados biométricos sensíveis.

## Solution

Implementar o módulo de **Frota de Totens de Autoatendimento** com as seguintes capacidades:

1. **Terminal Totem Homologado (Kiosk Mode):** Rota `/totem` otimizada para tablets em tela cheia, operando sob uma credencial de estação persistente vinculada à filial, utilizando o tipo de coletor oficial `"05"` (*Totem Compartilhado*).
2. **Reconhecimento Facial Server-Side Touchless:** O tablet enquadra o rosto, valida vivacidade (*liveness*) e envia o frame para o backend extrair os vetores matemáticos (embeddings numéricos) e identificar o colaborador por distância cosseno contra a base de colaboradores ativos do grupo empresarial, registrando a presença em fluxo 100% sem toque.
3. **Cláusula Pétrea de Coleta Livre (Portaria MTP nº 671/2021):** Mecanismo de contingência imediato no visor com teclado numérico virtual (*dial pad*) para registro manual via Matrícula/CPF + PIN de Ponto (4 a 6 dígitos), sempre retornando HTTP 200 e anexando a foto capturada com sinalização passiva de auditoria.
4. **Governança Multi-Filiais e Gestão da Frota:** Painel no DP (`/admin/totens`) para pareamento por QR Code/Token, monitoramento de conectividade via *heartbeat* periódico (alerta de queda > 5 min), telemetria e revogação remota de dispositivos.
5. **Mobilidade Interfiliais & Rastreabilidade Fiscal:** Ponto herda automaticamente a geolocalização e CNPJ da filial física onde o totem está instalado, permitindo que colaboradores registrem presença em qualquer unidade da organização.
6. **Contingência Offline Local:** Em caso de oscilação do Wi-Fi na recepção, o totem chaveia automaticamente para contingência offline via PIN, assina digitalmente a marcação no IndexedDB e sincroniza no restabelecimento da conexão.
7. **Privacidade e LGPD por Design:** Armazenamento isolado de embeddings numéricos, consentimento formal obrigatório no cadastramento biométrico e feedback visual efêmero de 3 segundos na tela do totem (sem exibição de CPF na fila).

## User Stories

1. As a collaborator arriving at the company, I want to stand in front of the entrance tablet and have my face recognized automatically, so that my punch is recorded instantly without having to type my credentials.
2. As a collaborator in a hurry, I want the punch recognition to happen in under two seconds without touching the screen, so that lines flow smoothly during peak shift change.
3. As a collaborator whose face was not recognized due to lighting or changes in appearance, I want an immediate button on the screen to type my badge/CPF and a 4-digit PIN, so that I am never blocked from recording my work hours.
4. As a collaborator visiting another branch of the company, I want the local tablet to recognize my face or PIN, so that I do not need special permissions to register my attendance away from my home branch.
5. As a collaborator standing in line, I do not want my full CPF, personal documents, or timesheet history exposed on the public tablet screen after punching, so that my privacy is protected from people behind me.
6. As a collaborator who just punched in, I want an ephemeral 3-second confirmation card with my first name and official time, so that I know my punch was recorded before the screen resets for the next coworker.
7. As a collaborator who lingered in front of the tablet after punching, I do not want the system to register multiple accidental punches, so that my timesheet remains accurate without unintended duplicate punches.
8. As a collaborator during a Wi-Fi outage at the reception, I want the tablet to allow me to punch in via PIN and photo offline, so that my attendance record is preserved even without an internet connection.
9. As a collaborator receiving my punch receipt, I want the digital Comprovante de Registro de Ponto to appear in my personal employee portal, so that I have legal proof of my attendance with NSR and SHA-256 signature.
10. As a collaborator onboarding into the company, I want to submit my official reference selfie with clear LGPD biometric consent through the employee portal, so that the totem can identify me on my first workday.
11. As a DP/HR administrator, I want to view all company totems across all branches in a centralized fleet dashboard, so that I can monitor the health and connectivity of all entrance stations.
12. As a DP/HR administrator, I want each tablet to send a heartbeat ping every 60 seconds, so that I am alerted immediately if a tablet goes offline or loses power for more than 5 minutes.
13. As a DP/HR administrator, I want to pair a new tablet in under a minute by scanning a setup QR Code or entering an activation token from the fleet panel, so that provisioning a branch tablet requires no complex IT setup.
14. As a DP/HR administrator, I want to remotely deactivate or revoke a tablet if it is stolen or damaged, so that unauthorized requests from that device are blocked immediately.
15. As a DP/HR administrator, I want each punch recorded by a totem to automatically inherit the CNPJ, address, and GPS coordinates of the branch where the tablet is located, so that labor audits verify presence at the actual physical facility.
16. As a DP/HR administrator reviewing the monthly timesheet, I want to see a "Totem Biométrico" badge with the facial recognition confidence score on each punch, so that I have certainty of identity.
17. As a DP/HR administrator reviewing an audit or labor inquiry, I want to view the photo captured during any totem punch (especially PIN fallbacks), so that I can visually verify attendance in case of dispute.
18. As a DP/HR administrator, I want to register or update the reference photo and PIN for any employee from their administrative profile, so that employees without smartphones can be onboarded seamlessly.
19. As a labor auditor inspecting the REP-P, I want all totem punches to follow the official Type 7 Portaria 671 AFD record format with strict NSR sequential ordering and chained SHA-256 hashes, so that legal compliance is indisputable.
20. As a company security officer, I want passive liveness detection on the totem camera, so that dishonest workers cannot punch in for absent coworkers by holding up printed photos or smartphone screens.

## Implementation Decisions

### Modules Built and Modified
- **Totem Core Module (Backend):** New dedicated domain router and use cases for station pairing, heartbeat telemetry, server-side biometric matching, Portaria 671 compliant punch recording, and offline batch sync.
- **BiometriaFacialPort & Adapters:** Domain interface isolating facial recognition operations (embedding extraction, cosine similarity comparison, and liveness detection), with a high-performance local production adapter and a deterministic mock adapter for CI test suites.
- **Fleet Management Module (Backend):** Extension of administrative routes to manage, list, inspect, and revoke totem terminal stations across branches.
- **Kiosk Frontend Application (`/totem`):** Dedicated full-screen kiosk view with dark oceanic cyan theme, live NTP-synchronized clock, animated oval face viewfinder, passive liveness capture, 3-second ephemeral confirmation card, 60-second duplicate cooldown, and virtual numeric dial pad for fallback.
- **Fleet Administration Page (`/admin/totens`):** UI table and cards displaying all paired totens with branch name, online/offline status badge, battery level, last ping timestamp, daily punch counter, pairing modal with QR code, and remote revoke action.

### Architectural Decisions
- **Server-Side Matching:** Tablets never store employee biometric vectors or reference photos locally. The tablet only runs lightweight presence framing and sends the frame to the backend. The backend computes embeddings and executes cosine similarity matching against active employees in memory.
- **Device Credential Isolation:** Tablets authenticate via a persistent station header (`X-Totem-Token`), corresponding to a hashed token stored in the database. Individual user login tokens are never stored on the shared tablet.
- **Portaria 671 Invariant (Coleta Livre):** The endpoint for punching via totem never returns HTTP 4xx for business schedule deviations or recognition failures. If recognition fails, fallback via badge/CPF + PIN is offered on the same screen, always resulting in HTTP 200 with captured photo and audit flags.
- **Global Search Scope with Branch Attribution:** The facial vector comparison searches against all active employees in the organization (enabling inter-branch mobility), but the recorded `marcacao` receives the `empresa_id`, `latitude`, and `longitude` of the specific physical branch where the totem resides.
- **Biometric Data Minimizaton (LGPD Art. 11):** Only mathematical float vectors (embeddings) are stored for matching in an isolated table linked to an explicit LGPD consent log.

### Schema Changes

```sql
-- Estações de Autoatendimento (Totens)
CREATE TABLE IF NOT EXISTS totens (
    id SERIAL PRIMARY KEY,
    empresa_id INTEGER NOT NULL REFERENCES empresas(id),
    identificador_dispositivo VARCHAR(64) NOT NULL UNIQUE,
    token_hash VARCHAR(128) NOT NULL,
    nome VARCHAR(100) NOT NULL,
    local_instalacao VARCHAR(150),
    ativo BOOLEAN DEFAULT TRUE,
    ultimo_ping_at TIMESTAMP WITH TIME ZONE,
    ip_origem VARCHAR(45),
    bateria_nivel INTEGER,
    versao_app VARCHAR(20),
    criado_em TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    criado_por_usuario_id INTEGER REFERENCES usuarios(id)
);

-- Embeddings Biométricos e Consentimento LGPD
CREATE TABLE IF NOT EXISTS colaboradores_biometria_facial (
    id SERIAL PRIMARY KEY,
    colaborador_id INTEGER NOT NULL UNIQUE REFERENCES colaboradores(id),
    embedding_vetor JSONB NOT NULL,
    foto_referencia_base64 TEXT,
    score_qualidade_cadastro FLOAT DEFAULT 1.0,
    termo_consentimento_lgpd_id INTEGER REFERENCES termos_consentimento_lgpd(id),
    atualizado_em TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    atualizado_por_usuario_id INTEGER REFERENCES usuarios(id)
);

-- Adição de PIN Numérico de Ponto na tabela colaboradores
ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS pin_ponto_hash VARCHAR(128);
```

### API Contracts

- `POST /api/totem/parear`: Authenticated by Admin. Body: `{ empresa_id, nome, local_instalacao }`. Returns: `{ token, identificador_dispositivo, totem_id }`.
- `POST /api/totem/heartbeat`: Authenticated by `X-Totem-Token`. Body: `{ bateria_nivel, versao_app }`. Returns: `{ status: "ok", timestamp_servidor }`.
- `POST /api/totem/reconhecer-e-registrar`: Authenticated by `X-Totem-Token`. Body: `{ foto_base64, liveness_confirmado }`. Returns: `{ sucesso: true, colaborador_id, colaborador_nome, nsr, data_hora_marcacao, hash_sha256, score_facial }`.
- `POST /api/totem/fallback-pin`: Authenticated by `X-Totem-Token`. Body: `{ identificador: "matricula ou cpf", pin, foto_base64 }`. Returns: `{ sucesso: true, colaborador_id, colaborador_nome, nsr, data_hora_marcacao, hash_sha256 }`.
- `POST /api/totem/sincronizar`: Authenticated by `X-Totem-Token`. Body: `{ batidas: [...] }`. Returns: `{ sucesso: true, sincronizados: int }`.
- `GET /api/admin/totens`: Authenticated by Admin/DP. Returns list of totens with status, branch info, and telemetry.
- `POST /api/colaboradores/{id}/biometria`: Authenticated by Admin or Collaborator. Body: `{ foto_base64, consentimento_lgpd: true }`. Computes and saves embedding.
- `POST /api/colaboradores/{id}/pin`: Authenticated by Admin or Collaborator. Body: `{ pin: "1234" }`. Hashes and saves PIN.

## Testing Decisions

### Seam Architecture (Highest Seam Possible)
The feature will be tested primarily at the **Public HTTP API layer** using FastAPI's test client against the full application context:
- Tests issue actual HTTP requests to `/api/totem/...` passing `X-Totem-Token` headers and test frames.
- Tests verify end-to-end execution: device validation, employee identification, Portaria 671 NSR monotonic increments, SHA-256 chain integrity, Event Sourcing stream events, and database persistence.
- The single internal boundary swapped for testing is `BiometriaFacialPort`, which uses `MockBiometriaAdapter` in automated test suites to return deterministic embeddings without requiring GPU hardware or OpenCV binary compilation in CI.

### Good Test Criteria
- Tests must verify observable system behavior (HTTP response codes, response payloads, NSR incrementing, SHA-256 chain validity, audit flags, and database state).
- Tests must never assert against internal implementation details, private methods, or intermediate local variables.
- Tests must ensure that negative scenarios (unrecognized face, bad lighting, wrong PIN) still satisfy Portaria 671 requirements (free collection, non-blocking fallback).

### Modules Tested
- Totem pairing, authentication, and heartbeat telemetry.
- Biometric recognition and immediate punch registration (online and offline sync).
- Non-blocking fallback via badge/CPF + PIN with photo attachment.
- Multi-branch attribution (coordinates and CNPJ inheritance).
- Cooldown and double-punch mitigation.
- Fleet management administration endpoints (listing, revocation).
- Biometric enrolment and LGPD consent logging.

### Prior Art
- `tests/test_ticket_01_rep_p_idempotency.py` (REP-P NSR transaction and SHA-256 chain verification).
- `tests/test_ticket_02_offline_sync.py` (Offline punch queue and batch synchronization).
- `tests/test_ticket_07_antifraud_isencao_lgpd.py` (Anti-fraud and LGPD telemetry).
- `tests/test_convites_domain.py` (Device and token management).

## Out of Scope

- Hardware manufacturing or physical enclosure design for the tablet kiosks.
- Thermal printing of paper receipts on the tablet (receipts are 100% digital pursuant to Portaria 671 REP-P provisions).
- Integration with turnstiles or physical access control relays (catracas eletrônicas) — can be addressed in a future integration epic.
- Video stream recording of the entire work shift (only individual punch frames and enrolment selfies are captured and retained).

## Further Notes

- All frontend UI elements adhere to the Kairós aesthetic guidelines: Manrope font hierarchy, Deep Oceanic Cyan palette (`#0A101D`, `#0D1524`, `#0EA5E9`), and Fira Code for NSR and fiscal hashes.
- Following every test execution with SQLite/Postgres in local environments, `python reset_ambiente.py` must be executed to keep the demonstration environment pristine.
