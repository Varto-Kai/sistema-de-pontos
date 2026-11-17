# 06: Auditoria Visual do Totem no Painel do DP e Comprovante Digital

**What to build:**
Conclusão da governança e visualização das marcações realizadas na frota de totens. No Espelho de Ponto mensal e nas telas de auditoria/tratamento do DP (`TimesheetPage` e `ManagerDashboardPage`), as marcações feitas em totens passam a exibir o selo visual de auditoria "Totem Biométrico" (com o score de confiança ex: 97%) ou "Totem (PIN Fallback)". O gestor/DP pode clicar na marcação para abrir o modal de inspeção visual, exibindo a foto capturada da presença, dados fiscais (NSR, hash SHA-256 e filial de origem). O Comprovante de Registro de Ponto digital fica acessível no portal individual do trabalhador.

**Blocked by:** 03 (Coleta por PIN no Totem) e 04 (Reconhecimento Facial Touchless)

**Status:** ready-for-agent

- [ ] Selo visual distintivo no Espelho de Ponto identificando marcações realizadas via Totem com score biométrico
- [ ] Modal de auditoria visual no frontend exibindo foto da batida, filial de origem, NSR, coletor e hash SHA-256
- [ ] Endpoint ou campo na leitura do espelho/marcações retornando URL/base64 da foto sob permissão estrita de DP/Gestor ou próprio colaborador (minimização LGPD)
- [ ] Disponibilização e download do Comprovante de Registro de Ponto digital no portal do colaborador
- [ ] Testes de interface e de permissões de acesso aos dados visuais de auditoria
