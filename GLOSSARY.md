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

**Modo Quiosque (Kiosk Mode)**:
Estado operacional imersivo de tela cheia restrita no tablet Android onde o aplicativo de Totem roda continuamente, bloqueando acesso a notificações, botão de início e menus do sistema operacional.
_Avoid_: Tela cheia genérica, app maximizado, modo janela

**Container de Runtime Android (Capacitor Bridge)**:
Camada de empacotamento nativo Android sobre a aplicação SPA React/Vite, provendo acesso a permissões de hardware (câmera, rede e tela ativa contínua) para tablets homologados.
_Avoid_: Wrapper genérico, WebView simples sem bridge

**Configuração de Endpoint do Totem**:
Parâmetro de rede configurável no tablet para apontamento dinâmico da URL base da API do backend Kairós antes ou durante a etapa de pareamento de estação.
_Avoid_: Hardcode de IP, URL fixa de servidor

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

**Horas Excedentes (Passivo Trabalhista)**:
Jornada cumprida além da escala contratual que gera créditos acumulados no banco de horas ou passivo pecuniário sob adicionais de 50%/100% perante a CLT caso não compensadas no ciclo.
_Avoid_: Sobras de horas, saldo positivo avulso, horas extras soltas

**Débito de Compensação**:
Déficit de jornada decorrente de atrasos, saídas antecipadas ou ausências parciais a ser compensado no ciclo vigente do banco de horas.
_Avoid_: Horas devidas, saldo negativo genérico, débito solto

**Anexo Comprobatório**:
Documento digital, atestado médico ou recibo operacional anexado a uma solicitação de Ajuste no PTRP, sujeito a sigilo e regras da LGPD.
_Avoid_: Anexo de batida, comprovante genérico, arquivo do ponto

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

### Férias e Prazos CLT

**Período Concessivo**:
Intervalo legal de 12 meses subsequente à conclusão do período aquisitivo durante o qual o empregador deve conceder e pagar o gozo de férias para evitar dobra financeira (Arts. 134 e 137 CLT).
_Avoid_: Prazo para folga, limite de férias

**Régua de Urgência de Férias**:
Esteira escalonada de monitoramento preventivo baseada nos dias restantes até a `data_limite_concessao`, dividida nas faixas Normal (>90d), Média Urgência (61–90d), Urgente (31–60d) e Crítico (≤30d ou vencida).
_Avoid_: Alerta de férias, cronômetro de descanso

### Gestão Eletrônica de Documentos (GED)

**Árvore Canônica de Documentos**:
Estrutura hierárquica e virtualizada do prontuário digital (`Unidade > Setor > Colaborador > Subpastas Canônicas`), derivada diretamente do cadastro corporativo e imune à criação desordenada de pastas livres.
_Avoid_: Pastas avulsas, diretórios soltos

**Subpasta Canônica**:
Categoria padronizada do prontuário digital (`Contratos & Termos`, `Atestados Médicos`, `Espelhos de Ponto Assinados`, `Saúde Ocupacional/ASO`, `Outros`) que governa o nível de sigilo, retenção legal e permissões de acesso.
_Avoid_: Categoria solta, tipo de anexo

### Estrutura Organizacional e Hierarquia

**Gerente de Setor**:
Liderança responsável por um Setor corporativo, detendo visão consolidada e poderes de aprovação sobre todas as equipes e colaboradores subordinados a esse setor.
_Avoid_: Chefe de departamento, gestor geral

**Supervisor de Equipe**:
Líder operacional direto responsável por uma Equipe específica de trabalho, com escopo de visualização e aprovação restrito aos colaboradores da sua equipe.
_Avoid_: Encarregado, líder avulso, coordenador solto

**Equipe**:
Célula operacional de trabalho vinculada a um Setor e subordinada a um Supervisor de Equipe, que congrega colaboradores de mesma escala ou turno de trabalho.
_Avoid_: Grupo, time genérico, pelotão

### Relatórios e Governança do DP

**Extrato Consolidado de Banco de Horas**:
Relatório gerencial analítico contendo saldos anteriores, créditos, débitos e saldos acumulados de todos os colaboradores ativos com banco de horas no período selecionado.
_Avoid_: Planilha de horas, extrato avulso

**Relatório de Absenteísmo e Atestados**:
Painel analítico e exportável que consolida o volume de faltas justificadas (atestados médicos), faltas injustificadas e o índice percentual de absenteísmo por Unidade e Setor.
_Avoid_: Lista de faltas, controle de atestados


