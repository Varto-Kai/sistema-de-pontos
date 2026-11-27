# ADR 007: Totem de Autoatendimento com Biometria Facial Server-Side e Fallback Conforme Portaria 671/2021

**Status:** PARCIALMENTE SUSPENSO (Biometria Facial desativada em 2026-11-27 até integração de motor real)  
**Data:** 2026-11-17  
**Decisores:** Victor Lacerda (@Varto-Kai) & Time de Arquitetura  
**Contexto do Projeto:** Kairós Core - Terminal Coletivo de Ponto na Entrada da Empresa (REP-P / Portaria MTP 671/2021 & LGPD)

---

## 1. Contexto e Problema de Negócio

Para agilizar o fluxo de entrada e saída na empresa e eliminar atritos operacionais de login diário em estações compartilhadas, o Departamento Pessoal (DP) demandou uma estação de autoatendimento (tablet posicionado na recepção/portaria) para coleta de ponto.

O fluxo desejado é 100% *touchless*:
> O colaborador se posiciona em frente ao tablet → a câmera enquadra o rosto → o sistema reconhece a identidade por biometria facial → o ponto é registrado de forma instantânea sem necessidade de login prévio ou digitação de credenciais.

Entretanto, esse modelo impõe desafios regulatórios, arquiteturais e de segurança que exigem decisões claras:
1. **Conformidade com a Portaria MTP nº 671/2021 (Art. 74 e 80):** O REP-P jamais pode bloquear ou recusar a marcação de ponto do trabalhador caso a biometria falhe (iluminação, óculos escuros, colaborador recém-admitido sem biometria prévia).
2. **Privacidade e Minimização LGPD (Art. 11):** Dados biométricos são dados pessoais sensíveis. Armazenar fotos ou vetores de todos os colaboradores na memória de um navegador/tablet compartilhado representaria um vetor de vazamento inaceitável.
3. **Prevenção contra Fraudes (Anti-Spoofing):** Risco de colaboradores tentarem registrar presença usando fotos estáticas impressas ou exibidas na tela de smartphones.
4. **Instabilidade de Conexão na Recepção:** Possibilidade de oscilações na rede Wi-Fi local durante os picos de troca de turno.

---

## 2. Decisão Arquitetural

Decidiu-se pela arquitetura de **Totem Homologado com Matching Facial Server-Side e Fallback Não-Bloqueante**, estruturada em seis pilares:

### Pilar 1: Estação Homologada (Kiosk Mode com Token de Dispositivo & Gestão de Frota)
- O tablet opera sob uma sessão de **Terminal Totem Homologado** provisionada previamente pelo DP/TI via pareamento seguro (QR Code / Token de ativação).
- As requisições do tablet trafegam com cabeçalho de autenticação do dispositivo (`X-Totem-Token`), identificando a unidade física e registrando as marcações sob o tipo de coletor oficial `"05"` (*Totem Compartilhado*).
- O sistema suporta **múltiplos totens distribuídos entre matriz e filiais** (Frota de Totens), com monitoramento central de status (Online/Offline, último ping e revogação remota).
- Marcações herdam automaticamente as coordenadas físicas (`lat_sede`, `lng_sede`) e o CNPJ da filial onde o totem está instalado.
- O matching facial server-side opera sobre a base global de colaboradores ativos da organização, garantindo **mobilidade interfiliais** plena (o colaborador pode bater ponto em qualquer filial).

### Pilar 2: Processamento e Matching Server-Side
- O tablet atua como capturador leve: detecta a presença e enquadramento de rosto localmente e envia o frame para o backend em tempo real.
- O backend extrai os vetores matemáticos (embeddings numéricos) e realiza o matching biométrico por distância cosseno contra a base de colaboradores ativos da empresa.
- Nenhum dado biométrico de terceiros permanece armazenado em cache no navegador do tablet, respeitando rigorosamente a LGPD.

### Pilar 3: Fallback Obrigatório por Matrícula/CPF + PIN Numérico (Cláusula Pétrea)
- Em conformidade estrita com a Portaria 671/2021, o sistema disponibiliza na mesma tela um botão de contingência imediata (**"Identificar por Matrícula/CPF + PIN"**).
- Caso o reconhecimento não localize o colaborador em até 2 tentativas ou o colaborador opte pelo registro manual, ele digita sua Matrícula/CPF e um PIN numérico rápido de 4 a 6 dígitos.
- A marcação é sempre gravada com sucesso (HTTP 200) e a foto capturada é anexada ao registro com o alerta passivo `BIOMETRIA_FALLBACK_PIN`.

### Pilar 4: Prova de Vida (Liveness Detection)
- O fluxo de captura incorpora verificação de vivacidade (*liveness passivo* / análise de micro-movimento) antes de submeter o frame ao matching, mitigando tentativas de apresentação de fotos estáticas ou telas digitais.

### Pilar 5: Experiência na Fila & Minimização de Dados Expostos
- O fluxo padrão de reconhecimento positivo é 100% *touchless* (sem toque na tela).
- Ao confirmar a Marcação, a tela exibe um feedback efêmero de 3 segundos (saudação com primeiro nome e hora oficial sincronizada com NTP.br) e reseta imediatamente para o próximo colaborador da fila.
- O Comprovante de Registro de Ponto digital (com NSR e hash SHA-256) é despachado automaticamente para o portal individual do trabalhador, sem expor dados fiscais ou CPF na tela pública da recepção.

### Pilar 6: Modo de Contingência Offline do Totem
- Se a conexão com a internet cair, o tablet entra automaticamente em contingência: solicita Matrícula/CPF + PIN numérico, captura a foto da presença, assina a marcação localmente com o par de chaves do Totem e enfileira no IndexedDB para sincronização segura quando a conexão restabelecer.

---

## 3. Consequências e Governança

### Consequências Positivas:
- **Agilidade e Alta Vazão na Portaria:** Marcações realizadas em menos de 2 segundos por pessoa, eliminando filas.
- **Segurança Jurídica Total:** Zero risco de autuação trabalhista por bloqueio de ponto (Portaria 671) e conformidade plena com a LGPD.
- **Higiene:** Operação 100% sem contato físico no tablet para o fluxo comum diário.
- **Auditabilidade Forense:** Fotos e scores de confiança armazenados no banco para inspeção visual do DP sempre que necessário.

### Consequências Negativas / Trade-offs Mitigados:
- **Dependência de Latência de Rede no Modo Online:** Mitigada pelo Modo de Contingência Offline que assume automaticamente a coleta caso a requisição ao servidor expire.
- **Calibração de Câmera e Iluminação:** Mitigada pela orientação visual de enquadramento na UI e pelo botão de fallback por PIN disponível a qualquer momento.

---

## 4. Adendo (2026-11-27) — Suspensão Temporária da Biometria Facial Simulada

Por decisão de produto e compliance (TASK-150 / Issue #163), o adaptador simulado `LocalBiometriaAdapter` foi removido do servidor até a contratação e integração de um motor biométrico facial real com prova de vida certificada:

- **Adapter Desativado (`DisabledBiometriaAdapter`):** Substitui `LocalBiometriaAdapter` na injeção de dependência de `BiometriaFacialPort`, levantando `ServiceUnavailableError` (HTTP `503`) nos métodos `extrair_embedding`, `calcular_similaridade` e `validar_liveness`, orientando o uso de Matrícula/CPF + PIN de Ponto.
- **Preservação de Contrato e Schema:** A porta `BiometriaFacialPort`, a tabela `colaboradores_biometria_facial` e o marcador passivo `BIOMETRIA_FALLBACK_PIN` permanecem intactos para futura ativação sem migrações destrutivas.
- **Operação do Totem:** O Totem de Autoatendimento opera diretamente via Matrícula/CPF + PIN, mantendo a câmera ativa exclusivamente para captura de foto simples de auditoria visual em cada marcação (online e offline).
