# Especificação Funcional: Sistema de Ponto Tangerino Core (v2)

Nov 4, 2026 · @Victor

## 1. Visão geral

O Tangerino Core é um REP-P em nuvem que coleta marcações de ponto por app, web e totem, trata a jornada e gera os arquivos exigidos pela fiscalização, em conformidade com a Portaria MTP nº 671/2021.

| Item | Definição |
| --- | --- |
| Branch / baseline | `001-tangerino-core-rep-p` |
| Status | Aprovada para planejamento (pendente de revisão jurídica trabalhista) |
| Normas de referência | Portaria MTP nº 671/2021 (Anexos V e VI), CLT (Art. 58, 59, 62, 71, 73, 66), Súmulas 60 e 366 do TST, Lei 605/49, Lei 8.213/91, LGPD (Lei 13.709/2018) |
| Metodologia | Spec-Driven Development (spec-kit): a spec descreve comportamento observável; endpoints, módulos e stack ficam no plano técnico |

### Premissas

- O REP-P não restringe horário de marcação, não faz marcação automática e não exige autorização prévia para sobrejornada.
- Todo parâmetro de cálculo (percentuais, tolerâncias, banco de horas, rubricas) é configurável por empresa ou por convenção coletiva; os valores citados nesta spec são padrões legais.
- O registro original da marcação é imutável. Qualquer correção gera um registro novo, vinculado ao original.
- Os números dos artigos da Portaria e os leiautes dos Anexos devem ser conferidos no texto oficial antes da implementação.

### Fora de escopo desta versão

- Integração com equipamentos REP-C e REP-A.
- Folha de pagamento (apenas exportação de eventos).
- Gestão de férias e afastamentos além do abono de faltas.
- Reconhecimento facial (a marcação biométrica entra apenas como ponto aberto na seção 9).

## 2. Glossário e modelo de domínio

| Termo | Definição no domínio |
| --- | --- |
| NSR | Número Sequencial de Registro. Inteiro estritamente crescente, iniciado em 1, sem lacunas, atribuído pelo servidor no momento em que o registro é gravado. |
| REP-P | Registrador Eletrônico de Ponto por Programa, executado em nuvem, com coleta multicanal (app, web, totem). |
| PTRP | Programa de Tratamento de Registro de Ponto: apuração, gestão do espelho e dos ajustes. |
| AFD | Arquivo Fonte de Dados: arquivo texto oficial gerado pelo REP-P, com cabeçalho, registros de marcação e demais tipos previstos no Anexo V, e trailer. |
| AEJ | Arquivo Eletrônico de Jornada: resultado do tratamento (jornadas, horários contratuais, ajustes e totais), conforme o Anexo VI. |
| Marcação | Registro original e imutável de uma batida de ponto, com NSR, data/hora, canal e hash. |
| Marcação incluída | Batida inserida pelo gestor no PTRP. É uma entidade separada, nunca altera a marcação original e é identificada como incluída no espelho e no AEJ. |
| Marcação pendente de sincronização | Batida capturada offline no dispositivo, ainda sem NSR e sem comprovante definitivo. |
| Hash do registro | Digest SHA-256 do registro conforme a composição definida no Anexo V da Portaria. |
| Cadeia de integridade | Encadeamento interno adicional: hash do registro concatenado com o hash da marcação anterior da mesma cadeia. Não substitui nem altera o hash legal. |
| Hora ficta | Redução legal da hora noturna urbana: 52 min 30 s de trabalho entre 22h e 5h contam como 60 min. |
| Geolocalização | Posição informada no momento da marcação, armazenada como evidência. Não bloqueia a marcação. |
| Competência | Mês de apuração da jornada, aberto, em revisão ou fechado. |

## 3. Histórias de usuário priorizadas

| # | História | Prioridade |
| --- | --- | --- |
| H1 | Registro multicanal com integridade | P1 |
| H2 | Registro offline e sincronização | P1 |
| H3 | Tratamento da jornada (tolerância, extras, noturno, intervalos) | P1 |
| H4 | Arquivos de fiscalização (AFD e AEJ) e espelho assinado | P1 |
| H5 | Ajustes e tratamento pelo gestor | P2 |
| H6 | Evidências de localização e antifraude | P2 |
| H7 | Exportação para folha de pagamento | P2 |

### H1. Registro multicanal com integridade (P1)

*Como colaborador, quero registrar meu ponto por app, web ou totem para ter a presença comprovada de forma legal, imutável e com comprovante.*

**Valor de negócio:** atender a Portaria 671 e dar segurança jurídica à empresa e ao empregado.

**Teste independente:** uma marcação válida gera um registro com NSR único, hash e comprovante, e o registro não pode ser alterado depois.

**Cenário 1.1: Registro online dentro da sede**

- **Dado** que o colaborador está autenticado e a 50 metros da sede
- **Quando** ele aciona "Bater ponto" pelo navegador
- **Então** o sistema grava a marcação com o próximo NSR consecutivo
- **E** calcula o hash do registro e o encadeia à marcação anterior da cadeia
- **E** emite o comprovante com NSR, data/hora, identificação do empregado e do empregador e hash

**Cenário 1.2: Registro fora da sede (home office ou externo)**

- **Dado** que a colaboradora está a 6 km da sede
- **Quando** ela registra pelo aplicativo
- **Então** a marcação é aceita normalmente
- **E** a posição e a distância da sede são gravadas como evidência, sem bloquear a batida

**Cenário 1.3: Batida duplicada por reenvio**

- **Dado** que o aplicativo reenviou a mesma requisição de marcação por falha de rede
- **Quando** o servidor recebe duas requisições com o mesmo identificador de idempotência
- **Então** apenas uma marcação é gravada, com um único NSR
- **E** o segundo envio recebe o mesmo comprovante

**Cenário 1.4: Duas batidas legítimas em sequência curta**

- **Dado** que o colaborador registrou ponto há 20 segundos
- **Quando** ele registra novamente com outro identificador de requisição
- **Então** o sistema grava a marcação e a sinaliza como "possível duplicidade" para o gestor
- **E** não a descarta

**Cenário 1.5: Marcação negada**

- **Dado** que o colaborador está inativo, com sessão expirada ou sem vínculo com o estabelecimento
- **Quando** ele tenta registrar
- **Então** o sistema recusa, explica o motivo e não consome NSR

**Cenário 1.6: Marcação concorrente**

- **Dado** que dois colaboradores registram no mesmo milissegundo
- **Quando** o servidor processa as duas
- **Então** cada uma recebe um NSR distinto, sem lacunas e sem repetição, e a cadeia de integridade permanece válida

### H2. Registro offline e sincronização (P1)

*Como colaborador sem conexão, quero que minha batida seja guardada no aparelho e enviada depois, sem perder o horário em que bati.*

**Teste independente:** uma marcação capturada offline preserva o horário original após a sincronização e só recebe NSR e comprovante definitivo no servidor.

**Cenário 2.1: Captura offline**

- **Dado** que o dispositivo está sem internet
- **Quando** o colaborador aciona o ponto
- **Então** o app guarda a batida em fila local com data/hora do aparelho e um marcador de tempo monotônico
- **E** exibe um recibo provisório informando que a marcação está pendente de sincronização e que não tem valor de comprovante definitivo

**Cenário 2.2: Sincronização**

- **Dado** que há marcações pendentes na fila
- **Quando** o dispositivo recupera a conexão
- **Então** o servidor grava cada marcação com NSR atribuído na ordem de gravação, preservando a data/hora original capturada
- **E** marca o canal como "offline"
- **E** emite o comprovante definitivo e o disponibiliza ao colaborador

**Cenário 2.3: Relógio do aparelho divergente**

- **Dado** que o horário do aparelho difere do horário do servidor além de um limite configurável (padrão: 5 minutos)
- **Quando** a marcação offline é sincronizada
- **Então** o sistema a grava com a data/hora original e a sinaliza como "divergência de relógio" para análise do gestor
- **E** guarda o desvio calculado como evidência

**Cenário 2.4: Pendência não sincronizada**

- **Dado** que uma marcação ficou pendente por mais de 24 horas
- **Quando** o prazo é excedido
- **Então** o app alerta o colaborador e o gestor visualiza a pendência como ocorrência

### H3. Tratamento da jornada (P1)

*Como gestor de RH, quero que o sistema compare as marcações com a escala contratual e apure horas trabalhadas, extras, adicional noturno, intervalos e inconsistências, para reduzir erros de folha e passivo trabalhista.*

**Valor de negócio:** conformidade com os Arts. 58, 59, 66, 71 e 73 da CLT e com as Súmulas 60 e 366 do TST.

**Teste independente:** dado um conjunto de marcações e uma escala, o motor de apuração devolve minutos normais, extras, noturnos, faltas e ocorrências, de forma determinística e repetível.

**Cenário 3.1: Tolerância dentro do limite**

- **Dado** que a jornada prevista é das 08:00 às 17:00 (480 minutos) e a tolerância padrão é de 5 minutos por marcação, com teto de 10 minutos por dia
- **Quando** o colaborador registra entrada às 08:04 e saída às 17:02
- **Então** os desvios (4 e 2 minutos) respeitam os dois limites
- **E** o sistema apura a jornada contratual exata de 480 minutos, sem atraso e sem hora extra

**Cenário 3.2: Tolerância excedida (conta o tempo inteiro)**

- **Dado** a mesma escala e a mesma tolerância
- **Quando** o colaborador registra entrada às 08:07 e saída às 17:00
- **Então** o desvio de 7 minutos ultrapassa os 5 minutos por marcação
- **E** o sistema apura 7 minutos de atraso integralmente, e não apenas os 2 minutos excedentes
- **E** com entrada às 08:05 e saída às 16:54 (desvios de 5 e 6 minutos), a saída antecipada excede 5 minutos, então os 11 minutos de desvio são apurados integralmente

**Cenário 3.3: Horas extras**

- **Dado** que o colaborador registrou das 08:00 às 12:00 e das 13:00 às 18:35 (575 minutos trabalhados)
- **Quando** o motor de apuração executa
- **Então** apura 95 minutos de extras, lançados como horas extras a 50% ou como crédito no banco de horas, conforme a regra da empresa
- **E** gera ocorrência se as extras do dia passarem de 2 horas (Art. 59 da CLT)

**Cenário 3.4: Trabalho noturno com hora ficta**

- **Dado** que o colaborador trabalhou das 22:00 às 05:00 (420 minutos de relógio)
- **Quando** o sistema apura o período noturno urbano
- **Então** converte os 420 minutos pelo fator 60 / 52,5
- **E** computa 480 minutos com adicional noturno (padrão legal de 20%, configurável por convenção)

**Cenário 3.5: Prorrogação da jornada noturna**

- **Dado** que o colaborador cumpriu a jornada noturna integral e continuou trabalhando até as 07:00
- **Quando** o sistema apura o trecho após as 05:00
- **Então** aplica o adicional noturno também ao trecho prorrogado (Súmula 60 do TST)
- **E** aplica a redução da hora ficta nesse trecho somente se a parametrização validada pelo jurídico assim definir

**Cenário 3.6: Intervalo intrajornada insuficiente**

- **Dado** uma jornada acima de 6 horas e um intervalo registrado de 30 minutos, quando o mínimo é de 1 hora
- **Quando** o motor de apuração executa
- **Então** gera a ocorrência "intervalo insuficiente" com os 30 minutos suprimidos
- **E** apura o tempo suprimido conforme a regra parametrizada (padrão: acréscimo de 50%, Art. 71, § 4º da CLT)

**Cenário 3.7: Intervalo entre jornadas**

- **Dado** uma saída às 23:00 e a entrada seguinte às 07:00 do dia seguinte (8 horas de descanso)
- **Quando** o motor de apuração executa
- **Então** gera a ocorrência "interjornada inferior a 11 horas" com a diferença de 3 horas

**Cenário 3.8: Jornada que atravessa a meia-noite**

- **Dado** uma jornada iniciada às 22:00 do dia 10 e encerrada às 05:00 do dia 11
- **Quando** o sistema apura o dia
- **Então** atribui a jornada inteira ao dia 10 (dia de início)
- **E** não gera falta no dia 11 por ausência de marcações naquele dia

### H4. Arquivos de fiscalização e espelho assinado (P1)

*Como auditor fiscal, empregador ou colaborador, quero obter o AFD, o AEJ e o espelho de ponto para comprovar legalmente o período trabalhado.*

**Valor de negócio:** cumprir a Portaria MTP nº 671/2021 em inspeções e dar transparência ao empregado. É P1 porque a obrigação existe desde o primeiro dia de operação.

**Teste independente:** o AFD gerado para um período contém todos os registros desse período, sem lacuna de NSR, e passa na validação de integridade.

**Cenário 4.1: Geração do AFD**

- **Dado** que existem marcações no período solicitado
- **Quando** o usuário autorizado solicita o AFD
- **Então** o sistema entrega um arquivo texto com o cabeçalho, os registros previstos no Anexo V para o período e o trailer com os totais
- **E** os NSR são contínuos e o hash de cada registro confere com o Anexo V

**Cenário 4.2: Geração do AEJ**

- **Dado** uma competência tratada
- **Quando** o usuário autorizado solicita o AEJ
- **Então** o arquivo traz marcações, horários contratuais, ajustes e totais apurados
- **E** as marcações incluídas pelo gestor e os abonos aparecem identificados como tais

**Cenário 4.3: Espelho de ponto assinado**

- **Dado** uma competência fechada
- **Quando** o colaborador abre o espelho e confirma a ciência
- **Então** o sistema registra a assinatura eletrônica com data/hora, identificação e hash do espelho
- **E** qualquer reabertura da competência gera uma nova versão do espelho, preservando as anteriores

**Cenário 4.4: Verificação de integridade**

- **Dado** a rotina periódica de verificação da cadeia de integridade e da sequência de NSR
- **Quando** ela detecta lacuna, duplicidade ou hash divergente
- **Então** o sistema abre um alerta crítico para o administrador, com o primeiro NSR afetado
- **E** não corrige nem remove nenhum registro automaticamente

### H5. Ajustes e tratamento pelo gestor (P2)

*Como gestor, quero ver ocorrências como batidas ímpares, atrasos e faltas e regularizá-las com justificativa, sem alterar o registro original.*

**Valor de negócio:** regularizar esquecimentos e abonar faltas justificadas, mantendo a trilha de auditoria exigida.

**Teste independente:** um ajuste aparece no espelho e no AEJ, com autor e justificativa, enquanto a marcação original permanece idêntica.

**Cenário 5.1: Inclusão de marcação esquecida**

- **Dado** um dia com 3 marcações (falta o retorno do almoço)
- **Quando** o gestor inclui a marcação das 13:00 com a justificativa obrigatória "Esquecimento de registro no retorno do almoço"
- **Então** o sistema cria uma marcação incluída, separada das marcações originais, com autor, data/hora do ajuste e justificativa
- **E** o dia passa a ter número par de marcações e a jornada é reapurada
- **E** a marcação incluída fica identificada no espelho e no AEJ e não entra na cadeia do AFD

**Cenário 5.2: Abono por atestado médico**

- **Dado** que o colaborador faltou e apresentou atestado válido
- **Quando** o gestor cadastra um ajuste do tipo `ABONO_ATESTADO` com período e anexo do atestado
- **Então** o débito de falta é removido e o dia é apurado como abonado
- **E** o CID só é gravado se informado, com acesso restrito a perfis autorizados (dado de saúde, LGPD)

**Cenário 5.3: Marcação desconsiderada**

- **Dado** uma marcação feita por engano
- **Quando** o gestor a desconsidera com justificativa
- **Então** ela deixa de entrar na apuração, mas permanece no AFD e no histórico

**Cenário 5.4: Ajuste sem justificativa ou em competência fechada**

- **Dado** uma tentativa de ajuste sem justificativa, ou em competência fechada
- **Quando** o gestor confirma
- **Então** o sistema recusa o ajuste sem justificativa
- **E** exige reabertura formal da competência, com trilha de auditoria, para ajustar a competência fechada

**Cenário 5.5: Solicitação de ajuste pelo colaborador**

- **Dado** que o colaborador percebeu um esquecimento
- **Quando** ele solicita o ajuste com justificativa
- **Então** a solicitação fica pendente para o gestor, que aprova ou rejeita com motivo
- **E** o colaborador é notificado da decisão

### H6. Evidências de localização e antifraude (P2)

*Como empresa, quero indícios de fraude e de trabalho externo sinalizados ao gestor, sem impedir o colaborador de registrar o ponto.*

**Teste independente:** uma marcação com indício de fraude é gravada normalmente e aparece na lista de ocorrências com o motivo.

**Cenário 6.1: Localização simulada**

- **Dado** que o aplicativo detecta localização simulada (mock location)
- **Quando** o colaborador registra
- **Então** a marcação é gravada e sinalizada como "localização suspeita"

**Cenário 6.2: Dispositivo não cadastrado**

- **Dado** que o colaborador registra por um aparelho não vinculado ao seu cadastro
- **Quando** a marcação chega ao servidor
- **Então** ela é gravada e sinalizada como "dispositivo novo" para validação do gestor

**Cenário 6.3: Colaborador sem controle de jornada**

- **Dado** um colaborador cadastrado como isento de controle (Art. 62 da CLT)
- **Quando** ele acessa o sistema
- **Então** nenhuma apuração de jornada é gerada para ele e a localização não é coletada

### H7. Exportação para folha de pagamento (P2)

*Como analista de folha, quero receber os eventos consolidados da competência com os códigos de rubrica da minha empresa.*

**Teste independente:** a exportação de uma competência fechada devolve exatamente os totais do espelho, com as rubricas mapeadas.

**Cenário 7.1: Exportação com rubricas mapeadas**

- **Dado** uma competência fechada e um mapeamento de rubricas cadastrado pela empresa (padrão: 001 Horas normais, 050 HE 50%, 100 HE 100%, 200 Adicional noturno, 301 Atrasos, 400 Banco de horas)
- **Quando** a exportação é solicitada
- **Então** o sistema devolve os eventos por colaborador, com as rubricas da empresa

**Cenário 7.2: Competência aberta**

- **Dado** uma competência ainda aberta
- **Quando** a exportação é solicitada
- **Então** o sistema recusa a exportação oficial e oferece apenas uma prévia identificada como provisória

**Cenário 7.3: Rubrica sem mapeamento**

- **Dado** que um tipo de evento não tem rubrica mapeada
- **Quando** a exportação é solicitada
- **Então** o sistema recusa a exportação e lista os eventos sem mapeamento

## 4. Casos de borda

- **Mudança de horário de verão ou de fuso:** marcações são gravadas com data/hora e deslocamento de fuso; a apuração usa o fuso do estabelecimento.
- **Marcação em dia de folga, feriado ou DSR:** toda a jornada vira extra, com percentual configurável (padrão 100%).
- **Número ímpar de marcações:** o dia fica com a ocorrência "marcação ímpar" e não gera apuração definitiva até regularização.
- **Colaborador com mais de um vínculo ou estabelecimento:** a cadeia de integridade segue o empregador; o espelho é por vínculo.
- **Admissão ou desligamento no meio da competência:** a apuração considera apenas os dias de vínculo.
- **Troca de escala no meio da competência:** cada dia é apurado pela escala vigente naquele dia.
- **Escalas especiais (12x36, tempo parcial, turnos de revezamento):** a escala define jornada, intervalos e regras de extras próprias, sem alterar o motor de apuração.
- **Falha do servidor durante a gravação:** a gravação é atômica; ou existe o registro completo com NSR e hash, ou não existe nada, sem NSR consumido em vão.
- **Reenvio após resposta perdida:** o identificador de idempotência devolve o mesmo comprovante.
- **Correção de dados cadastrais do colaborador:** não altera marcações já gravadas, e o histórico do cadastro é preservado.

## 5. Requisitos funcionais

| ID | Requisito | História |
| --- | --- | --- |
| FR-001 | O sistema deve registrar marcações por app, web e totem, com identificação do empregado e do canal. | H1 |
| FR-002 | Cada marcação deve receber NSR estritamente crescente, sem lacunas nem repetições, atribuído pelo servidor na gravação. | H1 |
| FR-003 | O sistema deve calcular o hash do registro conforme o Anexo V e, adicionalmente, o encadeamento interno com a marcação anterior da cadeia. | H1 |
| FR-004 | O sistema deve emitir o comprovante da marcação com os dados exigidos pela Portaria 671 imediatamente após a gravação. | H1 |
| FR-005 | O sistema não deve alterar nem excluir uma marcação gravada. | H1 |
| FR-006 | Requisições repetidas com o mesmo identificador de idempotência devem produzir uma única marcação. | H1 |
| FR-007 | O sistema deve gravar localização e distância da sede como evidência e nunca bloquear a marcação por localização. | H1, H6 |
| FR-008 | O app deve guardar marcações offline com data/hora e marcador monotônico e sincronizá-las preservando o horário original. | H2 |
| FR-009 | O recibo offline deve ser identificado como provisório; o comprovante definitivo só sai após a atribuição do NSR. | H2 |
| FR-010 | O sistema deve sinalizar divergência de relógio acima do limite configurável, sem descartar a marcação. | H2 |
| FR-011 | O sistema deve apurar a jornada por escala, aplicando tolerância de 5 minutos por marcação e 10 minutos por dia, e computar integralmente o desvio quando o limite for excedido. | H3 |
| FR-012 | O sistema deve apurar extras, banco de horas, adicional noturno com hora ficta e prorrogação noturna, com percentuais e regras configuráveis por empresa e convenção. | H3 |
| FR-013 | O sistema deve gerar ocorrências para marcação ímpar, atraso, falta, intervalo insuficiente, interjornada inferior a 11 horas e excesso de extras diárias. | H3 |
| FR-014 | O sistema deve atribuir a jornada que atravessa a meia-noite ao dia de início. | H3 |
| FR-015 | O sistema deve gerar o AFD com os registros previstos no Anexo V, validando a sequência de NSR e os hashes. | H4 |
| FR-016 | O sistema deve gerar o AEJ conforme o Anexo VI, identificando marcações incluídas e abonos. | H4 |
| FR-017 | O sistema deve permitir o fechamento da competência, a ciência e a assinatura eletrônica do espelho pelo colaborador e a reabertura com nova versão. | H4 |
| FR-018 | O sistema deve verificar periodicamente a integridade da cadeia e da sequência de NSR e alertar sem corrigir automaticamente. | H4 |
| FR-019 | Ajustes do gestor devem ser entidades separadas das marcações, com autor, data/hora e justificativa obrigatória, e nunca entrar na cadeia do AFD. | H5 |
| FR-020 | O sistema deve suportar os ajustes de inclusão de marcação, desconsideração de marcação e abono (atestado, falta legal e outros tipos configuráveis). | H5 |
| FR-021 | O sistema deve permitir que o colaborador solicite ajustes e que o gestor os aprove ou rejeite. | H5 |
| FR-022 | O sistema deve sinalizar indícios de fraude (localização simulada, dispositivo novo, duplicidade) sem impedir a marcação. | H6 |
| FR-023 | O sistema deve permitir cadastrar colaboradores isentos de controle de jornada, sem apuração e sem coleta de localização. | H6 |
| FR-024 | O sistema deve exportar eventos consolidados por competência fechada, com mapeamento de rubricas configurável por empresa. | H7 |
| FR-025 | O sistema deve registrar em trilha de auditoria todo acesso a dados de saúde e toda exportação de arquivos fiscais. | H4, H5 |

## 6. Entidades-chave

| Entidade | O que representa | Atributos principais | Regra de imutabilidade |
| --- | --- | --- | --- |
| Empregador / Estabelecimento | Quem responde pelo registro; define a cadeia de NSR | CNPJ/CPF, razão social, fuso, parâmetros de tolerância | Alterações geram histórico |
| Colaborador / Vínculo | Pessoa e contrato sujeitos ao controle | CPF, matrícula, estabelecimento, escala vigente, regime (controlado ou isento) | Alterações geram histórico |
| Marcação | Batida original | NSR, data/hora, fuso, canal, origem (online ou offline), hash do registro, hash encadeado, posição e distância, dispositivo, identificador de idempotência | Imutável |
| Comprovante | Documento entregue ao colaborador | NSR, data/hora, dados do empregado e do empregador, hash | Imutável |
| Marcação pendente | Batida offline ainda não sincronizada | Data/hora do aparelho, marcador monotônico, dispositivo | Vira Marcação após sincronizar |
| Escala / Jornada contratual | Horário esperado por dia | Entrada, saída, intervalos, tipo (padrão, 12x36, parcial), vigência | Versionada |
| Parâmetros de apuração | Regras por empresa ou convenção | Tolerâncias, percentuais, regras de banco de horas, rubricas, limite de divergência de relógio | Versionados |
| Ocorrência | Inconsistência detectada | Tipo, dia, severidade, status (aberta, tratada) | Histórico de tratamento |
| Ajuste | Intervenção do gestor | Tipo, autor, data/hora, justificativa, anexo, referência à marcação afetada | Imutável; correção gera novo ajuste |
| Competência / Espelho | Período apurado e fechado | Mês, versão, totais, assinatura do colaborador, hash do espelho | Cada versão é preservada |
| Evento de auditoria | Trilha de acesso e alteração | Quem, quando, o quê, origem | Imutável |

## 7. Requisitos não funcionais, privacidade e LGPD

- **Integridade:** a gravação da marcação, a atribuição do NSR e o cálculo do hash acontecem em uma única operação atômica. Falha parcial não deixa registro incompleto.
- **Disponibilidade:** o registro de ponto é o caminho crítico; a apuração e a exportação podem degradar sem impedir a marcação.
- **Desempenho:** metas de latência e volume estão em Critérios de sucesso.
- **Relógio confiável:** o horário oficial vem do servidor sincronizado por NTP; o horário do aparelho é só evidência.
- **Retenção:** marcações, AFD, AEJ e espelhos assinados são guardados pelo prazo legal aplicável, definido com o jurídico (ponto em aberto 5).
- **Dados pessoais:** coletar o mínimo necessário, com base legal definida para cada dado (execução do contrato de trabalho e obrigação legal).
- **Localização:** coletada apenas no instante da marcação, com aviso claro ao colaborador, e nunca de forma contínua.
- **Dados de saúde (CID):** opcional, cifrado, com acesso restrito e registro de cada leitura.
- **Biometria e reconhecimento facial:** dado pessoal sensível; fora do escopo até haver decisão jurídica e relatório de impacto (RIPD).
- **Segurança:** autenticação forte no app e na web, vínculo de dispositivo, cifragem em trânsito e em repouso, segregação por empregador (multi-tenant) e backup com teste de restauração.
- **Auditoria:** nenhum perfil, nem o administrador, edita ou apaga marcações; toda exportação de arquivo fiscal é registrada.
- **Acessibilidade:** o app e a web seguem WCAG 2.1 AA nas telas de marcação e de espelho.

## 8. Critérios de sucesso

Metas propostas; os valores de desempenho devem ser confirmados com a equipe técnica.

| ID | Critério | Meta |
| --- | --- | --- |
| SC-001 | NSR duplicado ou com lacuna em produção | 0 |
| SC-002 | Verificações de integridade da cadeia com falha | 0 |
| SC-003 | Latência da marcação online (p95, da requisição ao comprovante) | até 2 s |
| SC-004 | Marcações offline sincronizadas com o horário original preservado | 100% |
| SC-005 | Marcações duplicadas por reenvio | 0 |
| SC-006 | Apuração dos casos de teste de referência (cenários 3.1 a 3.8) | 100% de acerto |
| SC-007 | AFD de um mês para 1.000 colaboradores gerado em | até 60 s |
| SC-008 | Arquivos AFD e AEJ aprovados no validador oficial da Portaria | 100% |
| SC-009 | Ajustes que alteram marcação original | 0 |
| SC-010 | Disponibilidade mensal do endpoint de marcação | 99,9% |

## 9. Questões em aberto e validação

Estes pontos precisam de decisão antes do plano técnico. Os itens jurídicos pedem revisão de RH ou jurídico trabalhista.

1. O encadeamento SHA-256 entre marcações é compatível com a composição do hash do registro definida no Anexo V? Se houver conflito, o encadeamento fica só como controle interno.
2. A redução da hora noturna no trecho prorrogado após as 05:00 será aplicada? (Súmula 60 do TST)
3. A tolerância de 10 minutos por dia soma os desvios em módulo ou líquidos? A spec adota a soma em módulo.
4. Qual o enquadramento regulatório do REP-P para o produto? Pelo que lembro, é atestado técnico e termo de responsabilidade, sem homologação prévia; confirmar no texto da Portaria.
5. Qual o prazo de retenção de marcações, AFD, AEJ e espelhos assinados?
6. Haverá marcação por biometria ou reconhecimento facial? Exige base legal e RIPD.
7. Como tratar trabalho remoto por tarefa ou produção (Art. 62, III) na mesma base de colaboradores?
8. Quais tipos de registro do AFD, além de cabeçalho, marcação e trailer, são obrigatórios para este produto?
9. Quais regras de banco de horas serão suportadas (prazo de compensação, vencimento, acordo individual ou coletivo)?
10. O totem entra na primeira entrega? Se sim, falta definir o fluxo de identificação do colaborador e o modo offline do equipamento.
