# Manual do Usuário — Plataforma Kairós

Guia prático e ilustrado para utilização do **Kairós**, o sistema corporativo de registro, tratamento e gestão de ponto eletrônico em conformidade com a CLT e a Portaria MTP nº 671/2021.

---

## 1. Introdução e Acesso à Plataforma

O Kairós é acessível diretamente pelo navegador web (computador ou celular). As funcionalidades exibidas na tela adaptam-se automaticamente ao seu perfil de usuário:
- **Colaborador:** Foco na marcação diária de ponto e consulta/assinatura do espelho.
- **Gestor:** Foco no acompanhamento da equipe, controle de escalas e aprovação de ajustes.
- **Administrador / RH:** Gestão de convites, fechamento de períodos, importação de dados e relatórios de auditoria.

### 1.1 Primeiro Acesso (Convite e Onboarding)
1. Ao ser cadastrado pela empresa, você receberá um e-mail ou link de convite único.
2. Acesse o link de convite (`/onboarding?token=...`).
3. Defina sua senha pessoal de acesso e confirme.
4. **Termo de Consentimento LGPD:** No primeiro acesso, uma janela exibirá o termo de uso dos seus dados (como geolocalização e identificadores para fins trabalhistas). Leia e clique em **"Concordar e Continuar"**.

### 1.2 Login no Dia a Dia
1. Acesse o endereço da plataforma (ex: `http://localhost:5173/login`).
2. Digite seu **e-mail cadastrado** e sua **senha**.
3. Clique em **Entrar**. Você será redirecionado automaticamente para a tela correspondente ao seu perfil.

---

## 2. Manual do Colaborador

### 2.1 Bater Ponto (Tela Principal)
A tela de marcação é limpa e direta para agilizar o registro:

1. **Confirmação do Nome:** Veja seu nome e e-mail no topo da tela para garantir que é seu usuário.
2. **Relógio ao Vivo:** O relógio em tempo real exibe a hora exata oficial da marcação.
3. **Senha de Confirmação:** Digite sua senha pessoal no campo indicado.
4. **Botão Registrar:** Clique em **"Registrar Ponto"**.
5. **Confirmação Visual:** 
   - Uma mensagem verde confirmará o sucesso do registro com o horário exato gravado.
   - O comprovante da marcação fica salvo e pode ser consultado no espelho de ponto a qualquer momento.

> **Marcações em Atraso ou Fora de Horário:**
> Conforme a legislação, o sistema **nunca bloqueia o seu ponto**. Caso você registre o ponto fora da sua escala habitual ou com atraso, uma janela poderá abrir solicitando uma justificativa voluntária. Você pode preencher o motivo para que seu gestor avalie depois.

### 2.2 Bater Ponto Sem Internet (Modo Offline)
Se você estiver em trânsito, em campo ou sem sinal de internet:
1. Abra a página normalmente pelo celular ou notebook (após já ter feito login anteriormente).
2. O sistema identificará que você está sem conexão e ativará o **Modo Offline**.
3. Digite sua senha e clique em **Registrar**.
4. O ponto será gravado de forma segura na memória do seu dispositivo com um selo provisório.
5. **Sincronização Automática:** Assim que o aparelho se reconectar à internet, o sistema enviará suas batidas pendentes automaticamente, sem risco de perda.

### 2.3 Visualizar e Assinar o Espelho de Ponto (Menu "Espelho de Ponto")
No menu superior, clique em **"Espelho"** para acompanhar sua jornada no mês:

1. **Seleção do Mês:** Escolha o mês desejado no seletor de competência (ex: `2026-11`).
2. **Resumo de Horas:** O topo exibe os totais consolidados:
   - Total trabalhado vs. Total previsto do contrato.
   - Horas extras (50% e 100%).
   - Adicional noturno (se aplicável).
   - Saldo de banco de horas (positivo ou negativo) e dias de falta.
3. **Tabela do Mês:** Veja dia a dia todos os horários registrados, ocorrências (como atrasos ou abonos) e o saldo de cada dia.
4. **Assinatura Eletrônica:**
   - Ao final do mês de trabalho, confira se todos os horários estão corretos.
   - Clique no botão **"Assinar Espelho de Ponto"**.
   - O documento será assinado eletronicamente com carimbo de integridade, confirmando seu aceite formal.

---

## 3. Manual do Gestor (Menu "Painel PTRP")

O perfil de gestor tem acesso ao menu **"Painel Gestor"** para supervisionar sua equipe de liderados.

### 3.1 Acompanhamento da Equipe e Escalas
- **Quadro da Equipe:** Mostra os colaboradores sob sua gestão, cargo, escala atual e o status do dia.
- **Saldo de Banco de Horas da Equipe:** Gráfico/lista rápida de quem está com banco positivo alto, negativo ou dentro do normal.

### 3.2 Alerta de Inconsistências (Marcações Ímpares)
- O sistema lista em destaque funcionários que tiveram **marcação ímpar** (por exemplo: bateram entrada pela manhã e almoço, mas esqueceram de registrar o retorno ou a saída final).
- Isso permite alertar o colaborador a tempo para regularizar o registro antes do fechamento do mês.

### 3.3 Aprovação de Pedidos de Ajuste e Atestados
Na seção de **Solicitações de Ajuste**:
1. Veja a lista de pedidos enviados pelos colaboradores (ex: inclusão de batida esquecida ou atestado médico).
2. Para cada pedido, confira a data, o horário alegado e a justificativa/anexo.
3. **Aprovar:** Clique no botão verde de aprovação. O sistema recalcula automaticamente a jornada do colaborador no espelho.
4. **Recusar:** Clique no botão de recusa caso a solicitação não seja procedente, inserindo o motivo.

---

## 4. Manual do Administrador e RH

O administrador gerencia as configurações da empresa, usuários e o cumprimento fiscal.

### 4.1 Gestão de Usuários e Convites (Menu "Gestão de Usuários")
1. **Enviar Novo Convite:**
   - Preencha o e-mail do colaborador.
   - Escolha o nível de acesso (**Colaborador**, **Gestor** ou **Administrador**).
   - Vincule ao cadastro do colaborador correspondente e clique em **Enviar Convite**.
   - O sistema gera um link com validade de 48 horas. Você também pode copiar o link direto caso prefira enviar por WhatsApp ou Teams.
2. **Revogar ou Reenviar:** Você pode cancelar convites pendentes ou reenviar convites expirados com um clique.

### 4.2 Importação de Dados da Sólides / Legado (Menu "Migração")
Permite trazer o histórico de colaboradores e batidas de sistemas anteriores:
1. Clique no botão **Importar Dados (Sólides / Tangerino)**.
2. Selecione o arquivo de exportação (JSON/CSV) fornecido pela plataforma anterior.
3. O sistema valida os dados e importa colaboradores, matrículas e histórico de pontos sem duplicidades.

### 4.3 Auditoria Fiscal e Relatórios Oficiais (Menu "Auditoria Fiscal")
Esta tela atende diretamente a fiscalizações do Ministério do Trabalho e auditorias internas:
1. **Status da Cadeia de Hashes:** Um indicador visual atesta se 100% dos registros do sistema mantêm sua assinatura digital e integridade intacta (sem adulterações manuais no banco de dados).
2. **Download do AFD (Arquivo Fonte de Dados):**
   - Clique em **"Baixar AFD (Portaria 671)"** para obter o arquivo oficial exigido pela fiscalização do trabalho com todas as batidas brutas.
3. **Download do AEJ (Arquivo Eletrônico de Jornada):**
   - Clique em **"Baixar AEJ Tratado"** para obter o relatório oficial de horas trabalhadas e tratadas pelo motor CLT.
4. **Exportação para Folha de Pagamento:**
   - Gere o arquivo consolidado de rubricas (horas normais, extras, adicionais e descontos) para importar no software de folha de pagamento da empresa.

---

## 5. Dúvidas Frequentes (FAQ)

### O que fazer se eu esquecer de bater o ponto na saída?
Não tente bater ponto retroativo na tela principal. No dia seguinte, procure seu gestor ou envie uma solicitação de inclusão de batida com a justificativa para que ele insira o horário correto.

### O sistema não aceitou minha marcação porque estou sem sinal de internet?
O sistema aceita sim! Ele salva a marcação em modo offline no seu celular. Basta manter a página ou o aplicativo instalado até você ter conexão novamente para que a batida seja enviada.

### Esqueci minha senha de login ou de bater ponto, e agora?
Solicite ao administrador ou RH da sua empresa o envio de um novo link de redefinição de acesso.

### Posso assinar o espelho de ponto se tiver alguma marcação errada?
**Não assine.** Caso veja algum horário divergente, solicite o ajuste ao seu gestor primeiro. Somente clique em **Assinar Espelho de Ponto** quando todos os dias e horas estiverem corretos.
