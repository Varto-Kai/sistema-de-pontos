# Kairós — Registro Eletrônico e Tratamento de Ponto

Sistema corporativo de coleta imutável de marcações de jornada (REP-P), apuração trabalhista (PTRP), governança de competências mensais e conformidade fiscal/LGPD sob a Portaria MTP nº 671/2021 e CLT.

## Language

### Coleta de Ponto (REP-P)

**Marcação**:
Registro original e imutável de presença realizado pelo colaborador, numerado sequencialmente por NSR e encadeado criptograficamente ao registro anterior.
_Avoid_: Batida bruta, log de ponto, evento de relógio

**NSR (Número Sequencial de Registro)**:
Identificador numérico único, estritamente crescente e sem lacunas atribuído a cada Marcação no estabelecimento.
_Avoid_: ID da batida, contador de ponto

**Comprovante de Registro de Ponto**:
Recibo fiscal emitido ao colaborador imediatamente após cada Marcação, atestando data, hora, NSR e assinatura digital.
_Avoid_: Ticket, recibo de batida

**Totem de Autoatendimento**:
Terminal coletivo compartilhado homologado (REP-P) instalado em ponto fixo da empresa para registro rápido de Marcação sem necessidade de login individual.
_Avoid_: Tablet da portaria, quiosque genérico, relógio físico avulso

**Frota de Totens**:
Conjunto de terminais de autoatendimento distribuídos entre matriz e filiais, geridos e monitorados centralmente pelo DP.
_Avoid_: Tablets avulsos, parque de relógios, dispositivos soltos

**Biometria Facial**:
Identificador biométrico unívoco baseado em características e vetores faciais do colaborador, utilizado para autenticação sem atrito na Marcação.
_Avoid_: Foto de login, selfie de ponto, reconhecimento de imagem

**Prova de Vida (Liveness)**:
Mecanismo de verificação que atesta a presença física e humana do colaborador em tempo real no momento da captura facial, mitigando fraudes de apresentação.
_Avoid_: Detecção de foto falsa, anti-spoofing genérico, verificação de vivacidade

**PIN de Ponto**:
Código numérico confidencial de 4 a 6 dígitos utilizado exclusivamente para autenticação de contingência rápida em terminais de autoatendimento.
_Avoid_: Senha de rede, código de ponto, token de acesso

**Matching Facial Server-Side**:
Comparação vetorial biométrica executada no backend para identificação de colaboradores sem expor bases de dados faciais no dispositivo coletor.
_Avoid_: Reconhecimento local no tablet, biometria no browser

### Apuração e Tratamento (PTRP & CLT)

**Ajuste**:
Solicitação ou decisão formal de inclusão de horário esquecido, desconsideração de marcação indevida ou abono legal no tratamento de ponto, preservando intacta a Marcação original.
_Avoid_: Edição de ponto, alteração de batida, correção no AFD

**Competência**:
Período mensal de apuração trabalhista que governa se novas solicitações e aprovações de Ajuste estão abertas ou bloqueadas para fechamento de folha.
_Avoid_: Mês contábil, ciclo de folha

**Espelho de Ponto**:
Demonstrativo mensal consolidado e versionado da jornada do colaborador, contendo marcações originais, ajustes homologados, saldos e assinatura eletrônica.
_Avoid_: Relatório mensal, extrato de horas

### Fiscal, Identidade e Privacidade

**AFD (Arquivo Fonte de Dados)**:
Arquivo fiscal oficial contendo exclusivamente as Marcações originais coletadas pelo REP-P, sem interferência de Ajustes manuais.
_Avoid_: Exportação bruta, backup de ponto

**AEJ (Arquivo Eletrônico de Jornada)**:
Arquivo fiscal oficial contendo a jornada apurada no PTRP, distinguindo Marcações originais, Ajustes incluídos por gestores, ausências e totais.
_Avoid_: Relatório fiscal de tratamento

**Colaborador Isento (Art. 62 CLT)**:
Profissional dispensado de controle formal de jornada (cargo de confiança ou atividade externa incompatível), para o qual não se coletam coordenadas geográficas nem se apuram atrasos ou horas extras.
_Avoid_: Funcionário sem ponto, usuário livre

