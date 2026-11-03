# Especificação Funcional: Tela de Login Segura e Gestão de Sessão (RBAC)

> **Feature ID:** `003-tela-login-segura`  
> **Status:** EM ESPECIFICAÇÃO (Etapa 2 do Ciclo SDD)  
> **Prioridade:** P1 (Alta / Bloco Fundamental de Acesso)  
> **Conformidade:** OWASP ASVS v4.0, NIST SP 800-63B, LGPD (Lei 13.709/2018)

---

## 1. Visão Geral & Objetivos

Prover uma interface de autenticação corporativa moderna, limpa, responsiva e com segurança rigorosa em profundidade (*Defense in Depth*), garantindo que colaboradores, gestores e administradores acessem suas respectivas áreas funcionais de acordo com seu papel (RBAC), com proteção contra ataques de força bruta, sequestro de sessão e enumeração de credenciais.

---

## 2. Histórias de Usuário

### P1 — Autenticação Segura e Redirecionamento por Papel (RBAC)
- **Como** usuário corporativo (Colaborador, Gestora ou Administrador),
- **Quero** informar meu e-mail e senha cadastrados em uma interface clara e direta,
- **Para que** eu seja autenticado de forma segura e direcionado imediatamente para o ambiente correspondente às minhas atribuições profissionais (ex: Gestora vai para o Dashboard Utilitário de 3 Blocos; Colaborador vai para Bater Ponto / Espelho).

### P1 — Proteção Ativa contra Tentativas de Invasão (Rate Limiting)
- **Como** responsável pela conformidade e segurança da informação da empresa,
- **Quero** que tentativas excessivas e consecutivas de senhas incorretas sejam bloqueadas temporariamente por IP e por conta,
- **Para que** ataques de força bruta (*brute force*) e *credential stuffing* sejam mitigados automaticamente na camada de aplicação.

### P2 — Agilidade e Ergonomia Operacional (UX & Acessibilidade)
- **Como** usuário diário do sistema,
- **Quero** poder alternar a visibilidade da minha senha (ícone de olho), submeter via tecla `Enter` e contar com foco automático (`autofocus`),
- **Para que** meu processo diário de login seja rápido, sem atrito e sem erros de digitação.

### P2 — Modo Apresentação Rápida (Showcase / MVP)
- **Como** apresentador em reuniões executivas e demonstrações de produto,
- **Quero** ter a opção de preencher credenciais de teste em 1 clique (Gestora, Colaborador, Admin),
- **Para que** a demonstração do fluxo ponta a ponta ocorra com fluidez e dinamismo sem digitação repetitiva.

---

## 3. Requisitos Funcionais Numerados

- **`RF-001` (Interface de Login Responsiva & Clean):** O sistema deve fornecer uma tela de login dedicada, responsiva e proporcional à tela, contendo campos para `E-mail` e `Senha`, botão de submissão e feedback de status.
- **`RF-002` (Autenticação Criptográfica com Salt):** O backend deve verificar as senhas utilizando hashing PBKDF2-HMAC-SHA256 (mínimo de 100.000 iterações com salt único por usuário).
- **`RF-003` (Mensagens Anti-Enumeração de Contas):** Em caso de falha de credenciais, a resposta deve ser genérica: *"E-mail ou senha incorretos"*, impedindo a confirmação da existência de contas específicas.
- **`RF-004` (Comparação em Tempo Constante / Anti-Timing Attacks):** O processo de validação de login deve manter latência constante mesmo quando o e-mail não existe no banco, executando uma verificação sintética de hash.
- **`RF-005` (Rate Limiting por IP e Conta):** O backend deve bloquear temporariamente (por 1 minuto) qualquer IP ou conta que acumular 5 tentativas consecutivas de autenticação incorreta, retornando HTTP `429 Too Many Requests` com cabeçalho `Retry-After: 60`.
- **`RF-006` (Emissão e Segregação de Tokens de Sessão):**
  - **Access Token:** JWT de vida útil curta (15 minutos) contendo claims essenciais (`sub`, `role`, `colaborador_id`, `exp`).
  - **Refresh Token:** Token transmitido via cookie `HttpOnly`, `Secure` e `SameSite=Strict`, permitindo renovação de sessão sem expor credenciais ao JavaScript.
- **`RF-007` (Redirecionamento Inteligente Pós-Login):** Após autenticação bem-sucedida, o sistema deve direcionar o usuário com base em seu papel RBAC:
  - Papel `gestor`: Abre diretamente o *Dashboard do Gestor Utilitário (3 Blocos)*.
  - Papel `colaborador`: Abre a tela de *Bater Ponto* ou *Minhas Marcações*.
  - Papel `admin`: Abre o painel geral de administração.
- **`RF-008` (Alternância de Visibilidade de Senha):** O campo de senha deve dispor de controle para alternar o tipo de entrada entre `password` e `text`.
- **`RF-009` (Encerramento de Sessão / Logout Seguro):** Ação de logout que invalida o token local, limpa o cookie HttpOnly e redireciona para a tela de login.
- **`RF-010` (Trilha de Auditoria de Acesso):** Gravação de log estruturado de cada tentativa de login (sucesso/falha) com timestamp UTC-03, e-mail mascarado, IP e papel do usuário.

---

## 4. Casos de Borda e Tratamento de Erros (`EC-xxx`)

- **`EC-001` (Excesso de Tentativas - Brute Force):** Usuário erra a senha 5 vezes consecutivas.
  - *Comportamento Esperado:* Sistema bloqueia novas tentativas por 60 segundos, exibe mensagem clara com contador regressivo e loga o alerta de segurança com o IP de origem.
- **`EC-002` (E-mail com Formato Inválido ou Injeção de Código):** Entrada com caracteres maliciosos (`' OR '1'='1`) ou e-mail sem `@`.
  - *Comportamento Esperado:* Validação no frontend antes do envio e validação estrita no backend via `EmailStr` do Pydantic, retornando HTTP 422 Unprocessable Entity.
- **`EC-003` (Sessão Expirada durante a Operação):** Usuário passa mais de 15 minutos inativo e tenta realizar uma ação (ex: bater ponto ou aprovar ajuste).
  - *Comportamento Esperado:* Sistema tenta renovação transparente via Refresh Token (cookie HttpOnly). Se o refresh token também expirou, redireciona suavemente para a tela de login sem perda de dados não salvos.
- **`EC-004` (Colaborador com Termo LGPD Pendente):** Usuário autentica com sucesso mas ainda não aceitou o Termo de Consentimento Biométrico.
  - *Comportamento Esperado:* O sistema intercepta o acesso e apresenta obrigatoriamente o modal do termo LGPD antes de liberar as rotas operacionais.

---

## 5. Fora do Escopo (Non-Goals)

- Integração com Single Sign-On externo (Google Workspace / Microsoft Azure AD SAML) nesta fase de MVP.
- Autenticação física via crachá RFID ou leitor USB biométrico (mantém-se simulação por coletor web/mobile/totem).
- Recuperação de senha por e-mail com envio SMTP externo (para o MVP, senhas são redefinidas pelo Administrador no banco).

---

## 6. Clarificações & Decisões do Portão 1 (Aprovadas)

1. **Estrutura de Visualização no Frontend:**
   - **Decisão:** Visão Dedicada na SPA (*Single Page View*).
   - **Detalhe:** Quando o usuário não possui token válido, a aplicação oculta os menus laterais e exibe uma tela de autenticação centralizada, moderna e proporcional à tela (full-screen clean). Ao autenticar com sucesso, transiciona imediatamente para a área de trabalho sem recarregar a página.

2. **Reação ao Rate Limit (Proteção Anti-Brute Force):**
   - **Decisão:** Bloqueio Visual com Cronômetro Regressivo.
   - **Detalhe:** Quando a API retornar HTTP 429 (5 falhas consecutivas), o formulário de login desabilita o botão de submissão e exibe um banner de alerta animado com cronômetro regressivo (*"Muitas tentativas incorretas. Tente novamente em X segundos"*), reabilitando o acesso automaticamente ao zerar o tempo.

3. **Integração com GitHub:**
   - **Decisão:** Repositório remoto `https://github.com/Varto-Kai/sistema-de-pontos.git` confirmado e conectado na branch `main`. Cada tarefa do `tasks.md` será rastreada como issue, commitada e enviada via `git push`.
