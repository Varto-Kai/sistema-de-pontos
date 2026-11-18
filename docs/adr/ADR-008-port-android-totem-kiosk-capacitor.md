# ADR 008: Port Android do Totem Kiosk via Capacitor com Modo Imersivo e Configuração Dinâmica de Endpoint

**Status:** APROVADO  
**Data:** 2026-11-18  
**Decisores:** Victor Lacerda (@Varto-Kai) & Time de Arquitetura  
**Contexto do Projeto:** Kairós Core — Distribuição do Terminal Coletivo de Ponto para Tablets Android (REP-P / Portaria MTP 671/2021)

---

## 1. Contexto e Problema de Negócio

Com a homologação da interface e regras do Totem de Autoatendimento (definidas no [ADR-007](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema de Pontos/docs/adr/ADR-007-totem-biometria-facial-server-side.md)), os terminais físicos instalados nas portarias de matriz e filiais serão compostos por tablets Android dedicados fixados em suportes de parede ou balcão.

Operar uma aplicação web pura em navegador móvel (Chrome no Android) em ambiente público traz problemas severos:
1. **Risco de Saída do App:** Colaboradores na fila ou terceiros podem fechar a aba, acessar a barra de navegação do Android, abrir outros aplicativos ou desconfigurar o sistema.
2. **Apagamento de Tela (*Screen Timeout*):** O sistema operacional desliga a tela por inatividade energética, interrompendo o fluxo contínuo de autoatendimento.
3. **Resolução de Rede Local (*CORS / Localhost*):** O tablet precisa se comunicar com o backend Kairós em rede interna da empresa (ex: `http://192.168.X.X:8000`), exigindo flexibilidade de configuração do endpoint sem necessidade de recompilar o APK a cada mudança de IP.
4. **Permissões de Câmera e Hardware:** É imperativo conceder acesso contínuo e sem diálogos repetitivos de permissão à câmera frontal para detecção facial.

---

## 2. Decisão Arquitetural

Decidiu-se pela adoção do **Capacitor (Ionic)** como container nativo de runtime Android para a aplicação web React existente (`frontend/`), estruturado nas seguintes diretrizes:

### 2.1. Container Híbrido com Capacitor
- Manter o código fonte da interface do Totem 100% unificado na SPA React (`frontend/src/features/totem/`), evitando a duplicação de esforço e divergência de regras caso fosse desenvolvido um aplicativo nativo separado em Kotlin/Compose.
- O Capacitor compila o build de produção Vite (`frontend/dist`) dentro de um projeto nativo Android Gradle padrão (`android/`).

### 2.2. Modo Quiosque Imersivo (*Full Immersive Kiosk*)
- Configuração de flags de sistema no `MainActivity` (`SYSTEM_UI_FLAG_IMMERSIVE_STICKY` / WindowInsetsController) para ocultar permanentemente a barra de status e a barra de navegação virtual do Android.
- Inclusão do plugin `@capacitor-community/keep-awake` (ou `FLAG_KEEP_SCREEN_ON`) para garantir que o display do tablet nunca entre em modo de suspensão durante a operação da recepção.
- Fixação da orientação de tela preferencial em Retrato (*sensorPortrait*), garantindo a melhor ergonomia de enquadramento facial vertical e alinhamento com suportes e totens de pedestal corporativos.

### 2.3. Resolução Dinâmica de Endpoint & Gesto de Manutenção
- Implementação de um fluxo de configuração de rede no primeiro boot do app Android ou via **Gesto Administrativo** (5 toques no canto superior direito do visor + confirmação com PIN de administrador).
- O endereço base da API (`apiUrl`) configurado é persistido de forma segura no dispositivo e reutilizado por todas as chamadas HTTP e conexões de telemetria.

### 2.4. Permissões Nativas de Câmera e Rede
- Inclusão no `AndroidManifest.xml` das permissões `android.permission.CAMERA`, `android.permission.INTERNET`, `android.permission.ACCESS_NETWORK_STATE` e `android.permission.WAKE_LOCK`.
- Configuração do `WebChromeClient` interno do Capacitor para auto-concessão de permissões de captura de mídia ao domínio local do WebView (`http://localhost` / `capacitor://localhost`).

---

## 3. Consequências e Trade-offs

### Consequências Positivas:
- **Zero Redundância de Código:** 100% dos componentes visuais (Deep Oceanic Cyan), temas, sons e lógica de contingência offline em IndexedDB são idênticos no browser e no Android.
- **Portabilidade:** Geração de APK/AAB instalável em qualquer tablet Android moderno (Android 8.0+ / API 26+).
- **Segurança Operacional:** Bloqueio de navegação fora do app, mantendo o tablet blindado exclusivamente para a função de relógio de ponto da empresa.

### Consequências Negativas / Mitigações:
- **Necessidade do Toolchain Android para Build de Produção:** A geração do arquivo `.apk` final exige Android SDK/Gradle. Mitigado pela possibilidade de gerar o projeto nativo via Capacitor no repositório e executar a compilação via Gradle wrapper (`./gradlew assembleDebug`) ou Android Studio.
