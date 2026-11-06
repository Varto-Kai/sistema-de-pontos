# Especificação Funcional: Limite de 4 Pontos Diários e Tolerância de 5 Minutos

> **Feature ID:** `004-limite-4-pontos-tolerancia-5min`  
> **Status:** ESPECIFICAÇÃO & CLARIFICAÇÃO (Etapas 2 e 3 do Ciclo SDD)  
> **Prioridade:** P1 (Alta / Regra de Negócio Central de Coleta)  
> **Conformidade:** Portaria MTP 671/2021, CLT Art. 58/74, Governança SDD

---

## 1. Visão Geral & Objetivos

Implementar o controle de integridade da jornada diária do colaborador através de duas regras centrais de negócio:
1. **Limite Estrito de 4 Batidas por Dia:** Impedir batidas duplicadas acidentais e limitar a rotina diária às 4 etapas contratuais: Entrada, Saída Intervalo, Retorno Intervalo e Saída Final.
2. **Regra de Tolerância de 5 Minutos com Justificativa:** Qualquer batida registrada com desvio superior a 5 minutos (adiantada ou atrasada) em relação ao horário contratual da respectiva batida sequencial exige justificativa obrigatória, gerando uma pendência direta no **Bloco 1 (Pendências para Aprovação)** do Dashboard do Gestor.

---

## 2. Histórias de Usuário

### P1 — Prevenção de Batidas Duplicadas e Controle de Jornada (Colaborador)
- **Como** colaborador em ambiente de alta rotatividade e turnos definidos,
- **Quero** que o sistema controle automaticamente a sequência das minhas 4 batidas diárias (Entrada, Almoço Ida, Almoço Volta, Saída),
- **Para que** eu não registre pontos duplicados por engano e mantenha meu espelho regular.

### P1 — Justificativa Imediata de Divergência de Horário (Colaborador & Gestor)
- **Como** colaborador que teve um imprevisto (ex: trânsito, atendimento excedente),
- **Quero** poder justificar o motivo diretamente na tela de bater ponto quando meu registro divergir em mais de 5 minutos do horário previsto,
- **Para que** meu gestor imediato receba a solicitação no Bloco 1 do painel de liderança e aprove rapidamente em 1 clique.

### P2 — Bloqueio Amigável de Batida Excedente (5ª Batida)
- **Como** colaborador que já cumpriu os 4 registros do dia,
- **Quero** ver o status claro *"Jornada diária concluída (4/4 registros)"* com o botão desabilitado,
- **Para que** eu saiba que qualquer evento excepcional adicional deve ser solicitado formalmente via tela de Ajustes.

---

## 3. Requisitos Funcionais Numerados

- **`RF-001` (Sequência Determinística das 4 Batidas):** O sistema deve associar a batida atual com a escala do colaborador com base na contagem de registros válidos realizados no dia:
  - 1ª batida do dia $\rightarrow$ **Entrada Contratual** (`horario_entrada`, ex: `08:00`)
  - 2ª batida do dia $\rightarrow$ **Saída Intervalo** (`horario_saida_intervalo`, ex: `12:00`)
  - 3ª batida do dia $\rightarrow$ **Retorno Intervalo** (`horario_retorno_intervalo`, ex: `14:00`)
  - 4ª batida do dia $\rightarrow$ **Saída Final** (`horario_saida`, ex: `18:00`)
- **`RF-002` (Cálculo de Desvio da Tolerância de 5 Minutos):**
  - O backend e frontend devem calcular a diferença absoluta em minutos: $\Delta = |T_{\text{registro}} - T_{\text{previsto}}|$.
  - Se $\Delta \le 5\text{ minutos}$: A batida é considerada em conformidade horária e registrada sem necessidade de justificativa.
  - Se $\Delta > 5\text{ minutos}$: A batida é considerada divergente, ativando obrigatoriedade de justificativa.
- **`RF-003` (Sinalização de Justificativa na Interface):** Quando $\Delta > 5$ min, a interface exibe um card/modal de divergência com alerta em vermelho (*"marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior"*), oferecendo campo para envio de justificativa voluntária. Conforme a Portaria 671/2021 (Art. 74 e 80), o ponto é registrado livremente sem bloqueio (HTTP 200).
- **`RF-004` (Encaminhamento Automático ao Bloco 1 do Gestor):** Todo ponto divergente registrado com justificativa cria automaticamente um registro na tabela `ajustes` com status `PENDENTE`, vinculado à marcação, aparecendo imediatamente na lista de aprovação do Gestor.
- **`RF-005` (Coleta Livre e Irrestrita — Portaria 671 / TASK-053):**
  - **No Frontend:** Após a 4ª batida do dia, batidas subsequentes são aceitas e marcadas como *"Marcação Extra #N"*.
  - **No Backend:** O REP-P **não bloqueia** marcações adicionais nem marcações com atraso. Nenhuma requisição de registro é rejeitada com HTTP 400 ou 422 por horário.
- **`RF-006` (Endpoint de Status de Jornada Diária):** O backend fornece metadados com: quantidade de batidas hoje, próxima batida esperada, horário previsto, desvio em minutos, `aviso_atraso` e `exige_justificativa`.

---

## 4. Casos de Borda e Erros (`EC-xxx`)

- **`EC-001` (Marcação extra além da 4ª batida):** Requisição após 4 batidas.
  - *Comportamento:* Registrada normalmente com NSR sequencial e rotulada como *"Marcação Extra #N"*, em conformidade com o Art. 74 da Portaria 671.
- **`EC-002` (Divergência sem justificativa informada):** Envio de ponto com $\Delta > 5$ min sem preencher o campo `justificativa`.
  - *Comportamento:* O ponto é **gravado com sucesso (HTTP 200)** e sinalizado com alerta de auditoria `ATRASO_TOLERANCIA` para apuração no espelho / PTRP (sem recusa 422).
- **`EC-003` (Virada de Dia / Meia-Noite):** Na virada do dia (00:00:00), a contagem reinicia automaticamente para 0/4 batidas.
- **`EC-004` (Colaborador com horários padrão não preenchidos):** Se o colaborador não tiver intervalo configurado na escala, assume horário padrão `08:00 - 12:00 - 14:00 - 18:00`.

---

## 5. Fora do Escopo (Non-Goals)

- Permitir 6 ou mais batidas configuráveis por dia nesta versão (foco estrito na jornada de 4 batidas padrão de call center/escritório).
- Aprovação automática de divergências superiores a 2 horas (devem passar obrigatoriamente pela auditoria do gestor).

---

## 6. Clarificações & Decisões do Portão 1 (Aprovadas)

1. **Associação do Horário Previsto:**
   - **Decisão:** Automático por contagem sequencial de batidas do dia (1ª=Entrada, 2ª=Almoço Ida, 3ª=Almoço Volta, 4ª=Saída).
   - **Justificativa:** Adequado para alta rotatividade de escala e atendimento, garantindo rastreabilidade sem confusão de proximidade horária.
2. **Tratamento da 5ª Batida:**
   - **Decisão:** Bloqueio estrito no botão e no backend. Eventos extras devem ser solicitados via tela de Ajustes.
3. **Destino da Justificativa:**
   - **Decisão:** Encaminhar para o Bloco 1 (Pendências para Aprovação) do Gestor imediato, permitindo decisão com 1 clique.
