# Especificação Funcional (SDD): Sistema de Ponto Tangerino Core

**Branch / Baseline**: `001-tangerino-core-rep-p`  
**Status**: Homologado  
**Normas de Referência**: Portaria MTP nº 671/2021 (Anexos V e VI), CLT (Art. 58, 71, 73, 473)  
**Metodologia**: Spec-Driven Development (github/spec-kit + mattpocock/skills)

---

## 1. Glossário e Modelo de Domínio (Domain Modeling)

| Termo | Definição no Domínio |
| :--- | :--- |
| **NSR** | Número Sequencial de Registro. Identificador inteiro estritamente crescente iniciado em 1. |
| **REP-P** | Registrador Eletrônico de Ponto por Programa executado em nuvem para coleta multicanal. |
| **PTRP** | Programa de Tratamento de Registro de Ponto: motor de cálculo, apuração e gestão do espelho. |
| **AFD** | Arquivo Fonte de Dados: arquivo texto oficial gerado pelo REP-P (Registros 1, 7 e 9). |
| **AEJ** | Arquivo Eletrônico de Jornada: arquivo com o resultado do tratamento e consolidação de horas. |
| **Hora Ficta** | Conversão legal onde 52 minutos e 30 segundos de trabalho noturno (22h às 05h) contam como 60 min. |
| **Geofencing** | Validação da posição geográfica da marcação contra o raio de tolerância da sede da empresa. |
| **Hash Encadeado** | Digest SHA-256 gerado a partir dos dados da batida atual concatenados com o hash da batida anterior. |

---

## 2. Histórias de Usuário Priorizadas (User Scenarios & Testing)

### História 1: Registro Multicanal com Encadeamento SHA-256 (Prioridade: P1 - Essencial)
*Como colaborador, quero registrar meu ponto via App Mobile, Web ou Totem, para que minha presença seja comprovada de forma legal, imutável e com emissão imediata de comprovante.*

* **Valor de Negócio:** Atendimento do Art. 79 da Portaria 671 e garantia de integridade jurídica para a empresa e o empregado.
* **Teste Independente:** O endpoint `POST /api/ponto/registrar` deve gerar um registro Tipo 7, calcular o hash encadeado com base no último registro e emitir comprovante contendo NSR e Hash SHA-256.

#### Cenários de Aceite (Gherkin):
1. **Cenário 1.1: Registro Online com Sucesso dentro da Sede**
   - **Dado** que o colaborador "Victor Lacerda" está autenticado e a 50 metros da sede da empresa,
   - **Quando** ele clica em "Bater Ponto Agora" via navegador web,
   - **Então** o sistema deve gerar o próximo NSR consecutivo,
   - **E** calcular o Hash SHA-256 encadeado com o hash anterior,
   - **E** retornar o Comprovante de Registro de Ponto do Trabalhador com conformidade Portaria 671.

2. **Cenário 1.2: Registro em Home Office (Fora da Geocerca)**
   - **Dado** que a colaboradora "Mariana Costa" está trabalhando em home office a 6 km da sede,
   - **Quando** ela efetua a marcação pelo aplicativo mobile,
   - **Então** a batida é aceita e registrada normalmente,
   - **E** a distância da sede é persistida como evidência de trabalho externo.

3. **Cenário 1.3: Registro Offline com Sincronização Posterior**
   - **Dado** que o dispositivo está sem conexão à internet no momento da batida,
   - **Quando** o ponto é acionado,
   - **Então** o carimbo de data/hora é capturado imediatamente na fila local com indicador de conexão `1` (offline),
   - **E** sincronizado com o servidor central mantendo a integridade do carimbo original.

---

### História 2: Motor de Tratamento, Tolerância CLT e Ocorrências (Prioridade: P1 - Essencial)
*Como gestor de RH, quero que o sistema processe automaticamente as batidas diárias comparando-as com a escala contratual, para apurar horas trabalhadas, horas extras, adicional noturno, banco de horas e inconsistências.*

* **Valor de Negócio:** Eliminação de erros manuais de cálculo da folha, redução de passivo trabalhista e conformidade com os artigos 58 e 73 da CLT.
* **Teste Independente:** O módulo `CalculationEngine` deve receber uma lista de batidas diárias e retornar a jornada apurada com aplicação estrita da tolerância de 10 min e da hora ficta.

#### Cenários de Aceite (Gherkin):
1. **Cenário 2.1: Aplicação da Tolerância Legal do Art. 58 da CLT (Variação <= 10 min)**
   - **Dado** que a jornada prevista do colaborador é de 08:00 às 17:00 (480 minutos),
   - **Quando** ele registra entrada às 08:04 e saída às 17:02 (desvio líquido diário de 2 minutos a menos),
   - **Então** o sistema desconsidera a variação por estar dentro do limite diário de 10 minutos,
   - **E** computa a jornada contratual exata de 480 minutos sem gerar atraso nem hora extra.

2. **Cenário 2.2: Apuração de Horas Extras Fora da Tolerância (Variação > 10 min)**
   - **Dado** que o colaborador realizou batidas das 08:00 às 12:00 e das 13:00 às 18:35 (total de 575 min trabalhados),
   - **Quando** o motor de cálculo executa a apuração,
   - **Então** o sistema apura 95 minutos de Horas Extras a 50% (ou alimenta o saldo positivo do banco de horas).

3. **Cenário 2.3: Cálculo de Turno Noturno com Hora Ficta de 52m30s (Art. 73 CLT)**
   - **Dado** que o colaborador trabalhou das 22:00 às 05:00 (7 horas reais no relógio),
   - **Quando** o sistema apura o período noturno urbano,
   - **Então** converte as 7 horas reais (420 min) pelo fator $60 / 52.5$,
   - **E** computa exatamente 480 minutos (8 horas contratuais apuradas) com direito a Adicional Noturno.

---

### História 3: Ajustes e Tratamento pelo Gestor - PTRP (Prioridade: P2)
*Como gestor, quero visualizar ocorrências como batidas ímpares e atrasos para poder inserir batidas esquecidas com justificativa ou abonar faltas com atestados médicos.*

* **Valor de Negócio:** Regularização de esquecimentos de marcação e suporte legal à dispensa justificada de faltas (Art. 473 CLT).
* **Teste Independente:** O endpoint `POST /api/ajustes` deve vincular um ajuste com justificativa obrigatória e refletir na apuração do dia.

#### Cenários de Aceite (Gherkin):
1. **Cenário 3.1: Inclusão Manual de Batida Esquecida**
   - **Dado** um dia com 3 batidas registradas (marcação ímpar por esquecimento do retorno do almoço),
   - **Quando** o gestor inclui a marcação das 13:00 com a justificativa "Esquecimento de registro no retorno do almoço",
   - **Então** o número de batidas torna-se par e o sistema apura a jornada regular do colaborador.

2. **Cenário 3.2: Abono por Atestado Médico**
   - **Dado** que o colaborador faltou a um dia de trabalho e apresentou atestado médico válido,
   - **Quando** o gestor cadastra o ajuste do tipo `ABONO_ATESTADO` com o código CID e justificativa,
   - **Então** o sistema retira o débito de falta e computa a jornada como abonada.

---

### História 4: Fechamento, Espelho de Ponto e Arquivos Fiscais (Prioridade: P2)
*Como colaborador e auditor fiscal, quero ter acesso ao espelho de ponto assinado eletronicamente e aos arquivos oficiais de fiscalização (AFD) para comprovação legal do período trabalhado.*

* **Valor de Negócio:** Cumprimento da Portaria MTP nº 671/2021 para inspeções trabalhistas e integração com o sistema de folha de pagamento.

#### Cenários de Aceite (Gherkin):
1. **Cenário 4.1: Download do Arquivo Fonte de Dados (AFD)**
   - **Dado** a existência de registros de ponto no banco de dados,
   - **Quando** for requisitado o endpoint `GET /api/export/afd`,
   - **Então** o sistema entrega um arquivo `.txt` contendo o cabeçalho Tipo 1, linhas Tipo 7 com hash SHA-256 encadeado e o trailer Tipo 9.

2. **Cenário 4.2: Exportação para Folha de Pagamento**
   - **Dado** o encerramento da competência mensal,
   - **Quando** a rota `GET /api/export/folha/{mes_ano}` for acionada,
   - **Então** retorna os eventos consolidados com códigos de rubricas (001 Horas Normais, 050 HE 50%, 100 HE 100%, 200 Noturno, 301 Atrasos, 400 Banco de Horas).
