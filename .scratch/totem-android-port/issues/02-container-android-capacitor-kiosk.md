# 02: Container Android Capacitor com Modo Quiosque Imersivo e Orientação Vertical (GitHub #135)

**What to build:** Inicializar e configurar o projeto nativo Android (`android/`) via Capacitor sobre o frontend React, configurando `AndroidManifest.xml` com orientação fixa em Retrato (`sensorPortrait`), permissões (`CAMERA`, `INTERNET`, `ACCESS_NETWORK_STATE`, `WAKE_LOCK`), flags nativas de modo imersivo (`SYSTEM_UI_FLAG_IMMERSIVE_STICKY` e `FLAG_KEEP_SCREEN_ON`) no `MainActivity`, e auto-concessão de câmera no WebView.

**Blocked by:** 01: Resolução Dinâmica de Endpoint e Modal de Manutenção com Gesto Administrativo (#134)

**Status:** ready-for-agent

- [ ] Dependências `@capacitor/core`, `@capacitor/cli`, `@capacitor/android` instaladas e configuradas (`capacitor.config.ts`)
- [ ] Plataforma `android/` gerada e sincronizada com build Vite
- [ ] `AndroidManifest.xml` com `screenOrientation="sensorPortrait"` e permissões de câmera/rede/wakelock
- [ ] `MainActivity.java` com modo imersivo sticky, keep screen on e auto-concessão de WebChromeClient para câmera
- [ ] Documentação de build/sideload e scripts em `package.json`
