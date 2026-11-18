---
status: ready-for-agent
---

# Especificação: Port Android do Totem Kiosk via Capacitor com Modo Imersivo, Configuração Dinâmica de Endpoint e Validação E2E

## Problem Statement

O Departamento Pessoal (DP) e a equipe de Operações necessitam implantar terminais de autoatendimento coletivo de ponto (REP-P) em tablets físicos instalados nas portarias e recepções da matriz e de filiais da empresa. 

Atualmente, a aplicação do Totem foi construída como uma página web SPA (`/totem`). No entanto, a execução direta em navegadores móveis convencionais (como o Chrome no Android) em um ambiente público e desacompanhado apresenta falhas críticas de confiabilidade, segurança e usabilidade:
1. **Vulnerabilidade de Saída e Interrupção:** Qualquer colaborador ou terceiro na fila da portaria pode tocar nas barras de navegação virtuais do Android (Home, Back, Recents), puxar a barra de notificações do topo ou fechar a aba do navegador, interrompendo o serviço de registro de ponto.
2. **Apagamento de Tela (*Screen Sleep*):** Tablets desligam a tela por inatividade energética após alguns minutos, exigindo que o colaborador toque na tela ou aperte botões físicos de energia para religar o visor, quebrando a premissa de fluxo *touchless* (100% sem toque).
3. **Inflexibilidade de Rede e Endpoints:** O tablet precisa se conectar à API do backend Kairós através da rede corporativa ou IP local da filial (ex: `http://192.168.1.100:8000`). Se a URL for embutida de forma rígida em tempo de compilação (*hardcoded*), qualquer mudança de rede exigiria recompilar o pacote.
4. **Ergonomia e Enquadramento Inadequados:** Sem o travamento nativo de orientação de tela em modo vertical (*Portrait*), trepidações ou suportes giratórios podem rotacionar a tela acidentalmente, prejudicando o enquadramento oval da câmera facial.
5. **Dificuldade de Validação e Teste em Desenvolvimento:** Emuladores Android e ambientes de teste comumente não possuem webcams funcionais integradas, impedindo a validação de ponta a ponta do fluxo de reconhecimento facial durante o ciclo de desenvolvimento.

## Solution

Criar o **Container Nativo Android do Totem Kiosk** baseado em **Capacitor (Ionic)** integrado à SPA React existente, acompanhado de recursos nativos de quiosque e uma esteira completa de testes:

1. **Container Nativo Capacitor (`android/`):** Encapsular a aplicação React compilada em um projeto nativo Android Gradle, garantindo que 100% da interface Deep Oceanic Cyan, relógio atômico e lógica de contingência offline permaneçam unificados, sem redundância de código.
2. **Modo Quiosque Imersivo Permanente (*Full Immersive Kiosk*):** Configurar o `MainActivity` com flags de sistema imersivas (`SYSTEM_UI_FLAG_IMMERSIVE_STICKY` / Android WindowInsetsController) ocultando a barra de status e barra de navegação virtual, e integrar mecanismo de KeepAwake para manter a tela continuamente acesa.
3. **Orientação Travada em Retrato (*sensorPortrait*):** Fixar a orientação do aplicativo em modo vertical no manifesto Android, maximizando o alcance ergonômico da câmera frontal para colaboradores de estaturas variadas.
4. **Resolução Dinâmica de Endpoint & Gesto de Manutenção:** 
   - Permitir a configuração e persistência local da URL base da API (`apiUrl`).
   - Disponibilizar menu administrativo secreto protegido por senha/PIN (acionado por **5 toques rápidos no canto superior direito** do visor), permitindo ao DP ou TI ajustar o IP da API, testar conectividade e forçar sincronização offline.
5. **Permissões Nativas de Câmera e Auto-Grant:** Conceder e auto-autorizar permissões de câmera (`CAMERA`) e rede (`INTERNET`, `ACCESS_NETWORK_STATE`, `WAKE_LOCK`) sem exibir diálogos repetitivos de confirmação no WebView.
6. **Simulador de Detecção Facial para Dev/Testes:** Disponibilizar injeção de frame biométrico de teste ativo somente em modo de desenvolvimento (`VITE_DEV_MODE=true`), permitindo testes do fluxo de matching facial em emuladores sem webcam.
7. **Esteira de Validação Automatizada E2E:** Suíte de testes automatizados cobrindo a integridade dos endpoints do totem, autenticação por token de dispositivo, matching biométrico facial com prova de vida, contingência por PIN e reconexão offline.

## User Stories

1. As a collaborator in line at the company entrance, I want to approach the vertical tablet and immediately see my face in the oval frame, so that my attendance is recorded without me having to touch the screen or wake up the tablet.
2. As a collaborator of any height (1.50m to 1.95m), I want the totem to be locked in portrait orientation with a large vertical capture area, so that my face is centered naturally without awkward bending.
3. As a collaborator in a hurry, I do not want the tablet screen to flicker, rotate, or show Android notification popups, so that my punch experience is instantaneous and free of distractions.
4. As a collaborator whose face is not recognized, I want the keypad on the lower half of the vertical screen to let me enter my badge/CPF and 4-digit PIN, so that I am never blocked from punching in accordance with Portaria 671/2021.
5. As an IT technician installing a tablet at a new branch, I want to configure the server URL (e.g. `http://192.168.0.50:8000`) directly on the screen upon first launch, so that I do not need to recompile the app for different branch subnets.
6. As an IT technician servicing an installed totem, I want to tap 5 times on the top right corner and type the admin PIN, so that I can open the maintenance drawer to diagnose Wi-Fi connectivity, check battery levels, or update network settings.
7. As an IT technician or DP manager, I want unauthorized collaborators to be unable to exit the kiosk or reach the Android settings, so that the tablet remains exclusively dedicated to time tracking.
8. As a DP administrator, I want each punch recorded through the Android totem to carry the official collector code `"05"` and inherit the branch's GPS coordinates and CNPJ, so that labor audits verify on-site presence.
9. As a developer running the totem on the Android emulator without a physical webcam, I want a test face trigger in dev mode, so that I can test the full server-side facial recognition and punch receipt flow without hardware dependencies.
10. As a QA automation engineer, I want automated E2E integration tests to validate totem pairing, face matching, PIN fallback, and offline sync in the CI/CD pipeline, so that regressions in the kiosk API are caught immediately.

## Implementation Decisions

### Arquitetura e Módulos do Sistema
```mermaid
flowchart TD
    subgraph AndroidTablet["Tablet Android (Kiosk Mode)"]
        direction TB
        MW["MainActivity (Android Native)"]
        WV["WebView (Capacitor Bridge)"]
        KW["KeepAwake & WindowInsets (Immersive)"]
        SPA["React SPA (/totem)"]
        LS["Preferences / Local Storage (apiUrl & X-Totem-Token)"]
        IDB["IndexedDB (Offline Punch Queue)"]
        
        MW --> KW
        MW --> WV
        WV --> SPA
        SPA --> LS
        SPA --> IDB
    end

    subgraph BackendCore["Backend Kairós (FastAPI)"]
        direction TB
        TR["Totem Router (/api/totem/*)"]
        BF["BiometriaFacialPort (Liveness & Embeddings)"]
        ES["Event Store (Marcação Registrada REP-P)"]
        RM["Read Models (Colaboradores & Totens)"]
        
        TR --> BF
        TR --> ES
        TR --> RM
    end

    SPA -- "HTTP / JSON (Dynamic apiUrl + X-Totem-Token)" --> TR
```

### Decisões Técnicas Detalhadas
- **Container Capacitor:** Inicialização do Capacitor no diretório `frontend/` com `@capacitor/core`, `@capacitor/cli` e `@capacitor/android`.
- **Controle de Resolução de Endpoint:**
  - Criação de utilitário canônico `getApiBaseUrl()` no frontend que consulta `localStorage.getItem('kairos_totem_api_url')`, caindo em fallback para `import.meta.env.VITE_API_BASE_URL` ou a origem atual.
  - Disponibilização de modal de configuração de rede acionada quando o totem não possui URL configurada ou via gesto de 5 toques no topo direito com autenticação de PIN admin.
- **Modo Quiosque no `MainActivity.java`:**
  - Aplicação de `FLAG_KEEP_SCREEN_ON` na janela Android.
  - Implementação de `onWindowFocusChanged` com `SYSTEM_UI_FLAG_IMMERSIVE_STICKY`, `SYSTEM_UI_FLAG_FULLSCREEN` e `SYSTEM_UI_FLAG_HIDE_NAVIGATION`.
- **Manifesto Android (`AndroidManifest.xml`):**
  - Orientação fixa: `android:screenOrientation="sensorPortrait"`.
  - Permissões declaradas: `CAMERA`, `INTERNET`, `ACCESS_NETWORK_STATE`, `WAKE_LOCK`.
  - Configuração do WebView no `CapacitorBridge` para permitir `onPermissionRequest` de mídia sem prompts repetitivos.
- **Injeção de Face de Simulação:**
  - Em `TotemKioskPage.tsx`, se `import.meta.env.DEV` for verdadeiro ou flag `simulacao=true`, exibir discretamente botão de injeção facial de teste que envia frame sintético mapeado para um colaborador pré-cadastrado no banco de dados.

## Testing Decisions

- **Testes de Comportamento Externo (Black-Box):** A validação dos endpoints e contratos de totem deve testar o protocolo HTTP real (`TestClient` do FastAPI), validando que nenhuma requisição válida de marcação retorne HTTP 4xx (garantia incondicional da Portaria 671/2021).
- **Módulos Testados:**
  1. `backend/routers/totens.py`: Pareamento de estação, telemetria/ping, matching facial com prova de vida, contingência de fallback por PIN e sincronização em lote de registros offline.
  2. `frontend/src/features/totem/`: Resolução dinâmica de endpoint, persistência de token do totem, acionamento do gesto de 5 toques e enfileiramento offline no IndexedDB.
- **Prior Art / Testes Existentes:**
  - `tests/test_ticket_27_coleta_totem_pin_fallback.py`
  - `tests/test_ticket_29_totem_contingencia_offline.py`

## Out of Scope

- Gerenciamento de MDM corporativo de terceiros (AirWatch, Knox, Intune). O app implementa modo quiosque de software nativo sem depender de MDM externo.
- Leitura de crachá físico via RFID/NFC acoplado ao tablet (o escopo foca em Biometria Facial Touchless e Matrícula/PIN no visor).

## Further Notes

- Todas as marcações coletadas através do aplicativo Android no Totem devem emitir comprovante digital assinado com NSR sequencial e algoritmo SHA-256 encadeado no Event Store, disponibilizado no portal do colaborador.
