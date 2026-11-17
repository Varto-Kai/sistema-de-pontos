# 02: Gestão da Frota de Totens e Pareamento Multi-Filiais

**What to build:**
Módulo administrativo completo para o DP/TI gerenciar a frota de totens instalados na matriz e nas várias filiais da empresa. Permite cadastrar uma nova estação de totem vinculando-a ao CNPJ e endereço da filial, gerar um código de pareamento único (token/QR Code) para ativação do tablet, emitir e validar o token de estação persistente (`X-Totem-Token`), receber telemetria de heartbeat periódico (a cada 60s) e revogar remotamente dispositivos em caso de manutenção ou perda.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Tabela `totens` criada com `empresa_id`, `identificador_dispositivo`, `token_hash`, `nome`, `local_instalacao`, `ativo`, `ultimo_ping_at`, `bateria_nivel` e `versao_app`
- [ ] Endpoint `POST /api/totem/parear` (Admin/DP) para geração de token de estação e pareamento do tablet
- [ ] Endpoint `POST /api/totem/heartbeat` (`X-Totem-Token`) para atualização periódica de status, bateria e conectividade
- [ ] Endpoint `GET /api/admin/totens` (Admin/DP) e `PATCH /api/admin/totens/{id}/revogar`
- [ ] Tela administrativa `/admin/totens` (Painel da Frota de Totens) no padrão Deep Oceanic Cyan (Manrope/Fira Code), com cards de status, modal de pareamento com QR Code e lista de dispositivos com badges online/offline (> 5 min sem ping)
- [ ] Testes de integração cobrindo ciclo de vida de pareamento, autenticação por token de dispositivo e detecção de status offline
