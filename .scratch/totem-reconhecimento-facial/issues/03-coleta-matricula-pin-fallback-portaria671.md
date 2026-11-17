# 03: Coleta por Matrícula/CPF + PIN Numérico no Totem (Fallback Portaria 671)

**What to build:**
Primeira versão operacional da rota Kiosk `/totem` para tablets. Um dispositivo pareado abre em tela cheia com relógio atômico ao vivo sincronizado via NTP.br, sem menus ou cabeçalhos do sistema. O colaborador digita sua Matrícula ou CPF e seu PIN de 4 dígitos no teclado numérico virtual (*dial pad*). A câmera do tablet captura a foto da presença e a API registra a Marcação sob o tipo de coletor `"05"` (*Totem Compartilhado*), herdando automaticamente as coordenadas e filial física do totem. Em conformidade pétrea com a Portaria 671 (Art. 74/80), o ponto é gravado com sucesso (HTTP 200) e exibe feedback efêmero de 3 segundos na tela antes de resetar.

**Blocked by:** 01 (Cadastramento Biométrico e PIN) e 02 (Gestão da Frota de Totens e Pareamento)

**Status:** ready-for-agent

- [ ] Endpoint `POST /api/totem/fallback-pin` autenticado por `X-Totem-Token`, aceitando identificador (matrícula ou CPF), PIN numérico e foto capturada
- [ ] Gravação no banco/Event Store sob coletor `"05"`, gerando NSR sequencial estrito, encadeamento SHA-256 (Portaria 671) e alerta de auditoria `BIOMETRIA_FALLBACK_PIN`
- [ ] Atribuição automática de coordenadas e CNPJ da filial do totem na Marcação
- [ ] Página Kiosk `/totem` responsiva em tela cheia (Deep Oceanic Cyan), relógio NTP de grande escala, teclado numérico virtual (*dial pad*) com teclas de toque acessíveis e botão de limpar/enviar
- [ ] Captura de frame da webcam no momento do registro de PIN
- [ ] Card de confirmação de presença exibido por 3 segundos com primeiro nome e hora oficial, resetando automaticamente para a tela inicial
- [ ] Testes de ponta a ponta validando registro de ponto por PIN, integridade do NSR e atribuição correta da filial
