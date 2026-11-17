# 05: Modo de Contingência Offline no Totem e Sincronização Local

**What to build:**
Mecanismo de tolerância a falhas para oscilações ou quedas na conexão Wi-Fi do tablet na entrada da empresa. Ao detectar perda de conectividade (ou timeout na API), a interface `/totem` transiciona automaticamente para o "Modo Contingência Offline", exibindo aviso discreto. Permite que colaboradores continuem registrando presença normalmente via Matrícula/CPF + PIN com captura de foto local. O registro é assinado digitalmente no cliente com a chave da estação e enfileirado no IndexedDB do navegador. Assim que a rede é restabelecida, a fila é enviada e processada pelo endpoint `POST /api/totem/sincronizar`.

**Blocked by:** 03 (Coleta por PIN no Totem) e 04 (Reconhecimento Facial Touchless)

**Status:** ready-for-agent

- [ ] Detecção de status de rede (`online` / `offline` e falhas de fetch) na aplicação do Totem
- [ ] Armazenamento persistente de batidas offline no IndexedDB seguro do tablet com fotos em base64 e assinatura digital da estação
- [ ] Transição visual de estado na UI do Totem (banner sutil de modo offline, desativando matching facial e mantendo PIN de contingência ativo)
- [ ] Endpoint `POST /api/totem/sincronizar` autenticado por `X-Totem-Token`, processando lote de batidas offline em transação atômica
- [ ] Disparo automático de sincronização ao capturar evento `online` no navegador
- [ ] Testes de integração validando enfileiramento, descarregamento de lote e consistência de NSR no backend
