# Visão Geral do Sistema: Regras de Negócio e Funcionalidades — Kairós

Este documento explica de forma simples e direta o funcionamento do **Kairós**, como o sistema está estruturado e quais regras ele segue. É ideal para compartilhar com colegas e equipes de negócio, RH ou produto.

---

## 1. O que é o Sistema?

O Kairós é uma plataforma digital para **registro e gestão de ponto eletrônico corporativo**, em total conformidade com a legislação trabalhista brasileira (**CLT e Portaria 671/2021**).

O sistema é dividido em duas partes fundamentais:

```mermaid
flowchart LR
    A[1. Coleta do Ponto] -->|Registros Brutos| B[2. Gestão e Apuração]
    B -->|Dados Tratados| C[Espelho de Ponto & Folha]
```

1. **Coleta do Ponto (REP-P):** O aplicativo ou site onde o colaborador registra o ponto no dia a dia. Tem foco em velocidade, segurança e garantia de que o registro não seja fraudado nem perdido.
2. **Gestão e Tratamento (PTRP):** O painel onde o RH e gestores acompanham jornadas, aprovam atestados/ajustes, calculam horas extras, atrasos e fecham o mês.

---

## 2. Como Funciona para Cada Papel

- **Colaborador:** Bate ponto pelo celular ou computador (mesmo sem internet), recebe o comprovante na hora, visualiza seu histórico do mês, anexa atestados médicos e assina o espelho de ponto no final do ciclo.
- **Gestor:** Visualiza a equipe, aprova ou recusa pedidos de ajuste e atestados, e acompanha quem esqueceu de bater ponto de saída ou entrada.
- **RH / Administrador:** Cadastra horários e escalas de trabalho, acompanha relatórios, audita fechamentos, encerra o mês e exporta as horas para a folha de pagamento.

---

## 3. Principais Regras de Negócio (Legislação e CLT)

### 3.1. O ponto nunca pode ser bloqueado
Por exigência da lei trabalhista, **o sistema jamais impede ou recusa o registro de ponto**. 
- Mesmo que o funcionário esteja atrasado, fora do horário, em dia de folga ou batendo repetidamente, a batida é sempre aceita.
- Qualquer divergência é analisada depois pelo gestor, nunca bloqueada no ato.

### 3.2. Tolerância de Horário (Regra dos 5 e 10 Minutos)
- **Tolerância Individual:** Pequenas variações de até **5 minutos** na entrada ou saída não são descontadas nem pagas como hora extra.
- **Tolerância Diária:** No somatório de todas as batidas do dia, o colaborador pode ter até **10 minutos** de variação sem impacto.
- **Atenção:** Se a soma ultrapassar 10 minutos (por exemplo, 11 minutos de atraso ou 12 minutos a mais), **todo o tempo é considerado**, e não apenas o que passou de 10.

### 3.3. Horas Extras
- **Hora Extra Padrão (50%):** Horas trabalhadas além da jornada normal em dias úteis.
- **Hora Extra em Folgas/Feriados (100%):** Horas trabalhadas em domingos de descanso ou feriados.

### 3.4. Trabalho Noturno (das 22h às 05h)
- **Adicional Noturno:** Acréscimo financeiro legal de **20%** sobre o valor da hora normal.
- **Hora Noturna Reduzida:** Para a lei, a hora noturna dura 52 minutos e 30 segundos. Na prática, quem trabalha 7 horas no relógio durante a noite cumpre o equivalente a 8 horas de trabalho.

### 3.5. Banco de Horas
- Horas a mais viram saldo positivo (crédito para folga).
- Horas a menos (atrasos ou saídas antecipadas) viram saldo negativo.
- O saldo final pode ser compensado em folgas ou pago no fechamento.

### 3.6. Registros Seguros e Inalteráveis
- Cada batida recebe um número sequencial e um código de segurança único (assinatura digital).
- Nenhuma batida original pode ser apagada ou editada no banco de dados. Qualquer correção entra como um histórico adicional de ajuste para garantir transparência jurídica.

---

## 4. Funcionalidades Práticas do Sistema

### 4.1. Bater Ponto
- **Na Web e no Celular:** Registro simples com confirmação visual.
- **Localização:** O sistema identifica se a marcação foi feita dentro do raio da empresa ou em trabalho externo/home office.
- **Funciona Sem Internet (Offline):** Se o colaborador estiver sem sinal, o ponto é salvo no próprio aparelho e enviado automaticamente assim que a conexão voltar.
- **Comprovante Digital:** O colaborador pode visualizar e salvar o comprovante de cada batida realizada.

### 4.2. Gestão de Ponto e Ajustes
- **Aviso de Batida Faltando (Marcação Ímpar):** O sistema avisa caso o colaborador tenha registrado a entrada, mas esquecido de bater a saída.
- **Pedidos de Ajuste:** O colaborador pode solicitar a inclusão de um horário esquecido ou anexar fotos/arquivos de atestado médico.
- **Aprovação pelo Gestor:** O gestor analisa as solicitações pendentes e aprova ou recusa com justificativa.

### 4.3. Espelho de Ponto e Fechamento
- **Extrato Mensal:** Relatório com todos os dias do mês mostrando horas trabalhadas, horas extras, faltas e saldo de banco.
- **Assinatura Digital:** Ao final do período, o colaborador confere o espelho e realiza sua assinatura direto na tela.
- **Fechamento do Mês:** O RH conclui o mês para impedir alterações e gera os arquivos integrados para a folha de pagamento e órgãos de fiscalização do trabalho.
