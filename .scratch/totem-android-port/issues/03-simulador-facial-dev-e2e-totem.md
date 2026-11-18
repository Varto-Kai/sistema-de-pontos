# 03: Simulador de Biometria Facial para Dev/Testes & Validação E2E Automatizada do Totem (GitHub #136)

**What to build:** Disponibilizar na interface do Totem um botão discreto de injeção de frame facial simulado (ativo exclusivamente em modo de desenvolvimento `import.meta.env.DEV` / `VITE_DEV_MODE=true`), permitindo testar o fluxo de reconhecimento facial em emuladores sem webcam física, e criar/validar uma suíte completa de testes E2E cobrindo pareamento de estação, ping/heartbeat, reconhecimento facial touchless, fallback por PIN (Portaria 671 HTTP 200) e contingência offline.

**Blocked by:** 01: Resolução Dinâmica de Endpoint e Modal de Manutenção com Gesto Administrativo (#134)

**Status:** ready-for-agent

- [ ] Botão discreto de injeção de face de teste em modo dev na UI do Totem (removido em produção)
- [ ] Suíte de testes automatizados E2E para todas as rotas e regras do Totem (`/api/totem/*`)
- [ ] Validação de typecheck e build de produção do frontend (`tsc` e `vite build`)
- [ ] Banco de demonstração resetado via `python reset_ambiente.py` ao final dos testes
