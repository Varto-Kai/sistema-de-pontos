# Especificação Funcional: Tela de Bater Ponto Minimalista e Bloqueio de Acesso Cruzado

> **Feature ID:** `005-tela-bater-ponto-minimalista`  
> **Status:** ESPECIFICAÇÃO & CLARIFICAÇÃO (Etapas 2 e 3 do Ciclo SDD)  
> **Prioridade:** P1 (Alta / UX Minimalista e Segurança Estrita)  
> **Conformidade:** Portaria MTP 671/2021, LGPD Art. 6 (Segurança e Finalidade), OWASP ASVS v4.0

---

## 1. Visão Geral & Objetivos

Redesenhar completamente a tela de "Bater Ponto" (Registro de Jornada) para uma interface **estritamente minimalista, utilitária e sem ruído visual**, focada na conversão imediata e com segurança inviolável:
1. **Interface Focada (Apenas 5 Elementos Principais):**
   - Campo de Login (identificador único / e-mail do colaborador logado).
   - Campo de Senha (confirmação expressa de presença e não-repúdio).
   - Exibição em destaque da Data atual.
   - Exibição do Horário atual em tempo real (relógio sincronizado com servidor NTP).
   - Botão de ação principal: **"Registrar"**.
2. **Restrições Visuais Rígidas (Zero Distrações):**
   - Ocultação total de comprovantes fiscais nesta tela (disponíveis apenas em consulta sob demanda no espelho/histórico).
   - Ocultação de listas de marcações brutas recentes nesta tela (alocadas na tela de Perfil / Tratamento).
3. **Bloqueio de Acesso Cruzado & Registro Estritamente Pessoal:**
   - O colaborador logado só pode registrar o próprio ponto.
   - É terminantemente proibido que qualquer usuário (inclusive **Gestores** ou **Administradores**) bata ou justifique ponto no lugar de terceiros. A tentativa resulta em bloqueio com `HTTP 403 Forbidden`.

---

## 2. Histórias de Usuário

### P1 — Registro Pessoal de Ponto sem Fricção (Colaborador)
- **Como** colaborador iniciando ou encerrando meu expediente,
- **Quero** uma tela limpa contendo apenas meu identificador, minha confirmação de senha, data e horário ao vivo com um botão "Registrar",
- **Para que** eu bata meu ponto em menos de 3 segundos, sem me perder em menus, comprovantes longos ou listas de marcações.

### P1 — Blindagem contra Ponto por Procuração (Compliance & Segurança)
- **Como** auditor de compliance e gestor de RH,
- **Quero** que a camada de backend garanta que nenhuma batida possa ser disparada em nome de outro colaborador, mesmo que quem esteja operando o sistema seja um Gestor ou Administrador,
- **Para que** não haja risco de ponto fantasma, fraude ou registro de ponto cruzado em auditorias fiscais do Ministério do Trabalho.

---

## 3. Requisitos Funcionais Numerados

- **`RF-001` (UI Minimalista Estrita):** A tela de bater ponto deve exibir exclusivamente os 5 elementos requeridos:
  1. Campo de Login (identificador único / e-mail)
  2. Campo de Senha (confirmação com alternador de visibilidade)
  3. Exibição da Data Atual
  4. Exibição do Horário Atual em Tempo Real
  5. Botão de Ação Principal: `"Registrar"`
- **`RF-002` (Proibição de Comprovantes na Tela de Registro):** É proibido exibir o card do comprovante de registro de ponto na tela de bater ponto. O comprovante é mantido gravado e pode ser consultado pelo colaborador em seu histórico/perfil.
- **`RF-003` (Proibição de Marcações Recentes na Tela de Registro):** É proibido exibir tabela ou lista de batidas brutas recentes na tela de bater ponto.
- **`RF-004` (Validação de Credencial no Momento do Registro):** O registro de ponto valida a senha informada contra o hash do colaborador autenticado antes de gravar a batida, garantindo autenticidade e não-repúdio.
- **`RF-005` (Bloqueio Universal de Acesso Cruzado no Backend):**
  - O backend vincula a batida estritamente ao `user["colaborador_id"]` do token JWT autenticado.
  - Qualquer requisição contendo `colaborador_id` diferente de `user["colaborador_id"]` é terminantemente rejeitada com `HTTP 403 Forbidden` (*"Violação de Segurança: Registro de ponto por terceiros é proibido. O colaborador só pode registrar o próprio ponto"*).
  - Se um usuário com role `admin` não possuir vínculo de colaborador ativo, não pode bater ponto, retornando `HTTP 400 Bad Request`.
- **`RF-006` (Feedback Rápido de Sucesso):** Após o clique em "Registrar", o sistema exibe feedback visual rápido (toast/modal leve com confirmação: *"Ponto registrado com sucesso às HH:MM"*) e limpa o campo de senha, mantendo a tela pronta para o próximo ciclo.

---

## 4. Casos de Borda e Erros (`EC-xxx`)

- **`EC-001` (Tentativa de Gestor bater ponto de Liderado):** Gestora autenticada tenta enviar payload com `colaborador_id` de Victor.
  - *Comportamento:* Backend rejeita imediatamente com `HTTP 403 Forbidden`.
- **`EC-002` (Senha Incorreta no Momento do Registro):** Usuário informa senha errada ao clicar em "Registrar".
  - *Comportamento:* Ponto não é gravado, exibindo erro claro *"Senha incorreta. Confirme suas credenciais para registrar o ponto"*.
- **`EC-003` (Colaborador bate com desvio > 5 min):** Aplica a regra da Feature 004, solicitando a justificativa antes de liberar o botão "Registrar".
- **`EC-004` (Tentativa da 5ª batida):** Aplica o bloqueio da Feature 004 (*"Jornada diária concluída - 4/4 batidas"*).

---

## 5. Fora do Escopo (Non-Goals)

- Permitir que líderes registrem ponto em contingência por subordinados (conforme exigência estrita do usuário: bloqueio absoluto de ponto cruzado).
