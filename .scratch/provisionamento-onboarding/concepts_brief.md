# Provisionamento de Identidades, Onboarding Corporativo & Governança Multi-Admin

* **Author:** Victor Lacerda (@Varto-Kai)
* **Date:** 2026-11-10

## Overview

Este documento estabelece o mecanismo de provisionamento de usuários e onboarding corporativo para o sistema de ponto eletrônico Kairós, cobrindo colaboradores, gestores e administradores no contexto de um provedor de internet (onde todos os funcionários possuem e-mail corporativo).

O objetivo central é eliminar a dependência técnica de desenvolvedores ("bus factor = 1") e remover credenciais padrão fixas (`admin123`, `gestor123`) em ambientes de produção. O sistema adota bootstrapping autônomo no Day-0 via variável de ambiente (`INITIAL_ADMIN_EMAIL`), onboarding seguro via links temporários de uso único (TTL de 24 horas), restrição de reenvio exclusiva a administradores e uma trava de governança de Multi-Admin (mínimo de 2 administradores ativos).

## Analysis

### 1. Contradições Inventivas e Resoluções (Lente Inventiva & Arquitetura)

* **Contradição Day-0: Inicialização Segura vs. Dependência do Desenvolvedor**
  * *Problema:* Sem um usuário master fixo ou acesso direto ao banco por parte do desenvolvedor, como o primeiro administrador institucional acessa uma instalação limpa?
  * *Resolução:* Bootstrapping declarativo via variável de ambiente (`INITIAL_ADMIN_EMAIL`). Na primeira inicialização (`init_db` / `lifespan`), se a contagem de usuários for zero, o sistema cria o registro inicial do primeiro administrador e gera um convite criptográfico com TTL de 24 horas. O link de ativação é emitido no console do servidor (stdout formatado) e disparado via serviço de e-mail. A credencial de acesso nunca passa pelas mãos da equipe de desenvolvimento.

* **Contradição da Governança: Mínimo de 2 Administradores vs. Day-0 Unilateral**
  * *Problema:* Exigir estritamente no mínimo 2 administradores ativos impediria o sistema de funcionar no primeiro dia, quando apenas 1 administrador foi ativado.
  * *Resolução:* Máquina de estados de governança em dois estágios:
    1. *Fase BOOTSTRAP_PENDING:* O sistema opera com 1 administrador, mas exibe alerta persistente no painel exigindo o convite do segundo administrador.
    2. *Fase FULLY_GOVERNED:* Ao concluir a ativação do 2º administrador, a trava torna-se rígida e irreversível. O sistema rejeita programaticamente qualquer tentativa de exclusão, inativação ou rebaixamento de cargo se o número total de administradores ativos for `<= 2`.

* **Desacoplamento Regulatório: Onboarding IAM vs. Coleta de Ponto (Portaria MTP 671/2021)**
  * *Problema:* Se um trabalhador ainda não concluiu o onboarding web ou o token de convite expirou, ele pode ser impedido de bater ponto?
  * *Resolução:* O Domínio 1 (REP-P / Coleta de Ponto) permanece 100% isolado do Domínio 5 (Identidade / IAM). A Portaria MTP nº 671/2021 (Art. 74 e 80) e a Cláusula Pétrea nº 4 do projeto determinam que a batida de ponto jamais pode ser recusada, bloqueada ou condicionada a credenciais web. O colaborador pode registrar ponto via matrícula/PIN ou relógio físico normalmente; o convite afeta unicamente o acesso ao portal web (visualização de espelho e solicitações de ajuste).

### 2. Dimensões de Segurança e Persistência de Dados

* **Armazenamento de Tokens Criptográficos:**
  * O token transmitido no link de e-mail é gerado via `secrets.token_urlsafe(32)`.
  * O banco de dados **nunca** armazena o token bruto. Persiste-se apenas o hash SHA-256 (`token_hash = sha256(raw_token)`). Em caso de vazamento de backup ou acesso não autorizado à tabela `convites_usuario`, os tokens não podem ser utilizados para sequestro de contas.
* **Política de Revogação em Cascata no Reenvio:**
  * Quando um administrador clica em "Reenviar Convite", todos os tokens pendentes anteriores para aquele e-mail são marcados como revogados (`revogado = 1`), e um novo token é emitido com janela renovada de 24 horas.
* **Segurança de Senha e Consentimento LGPD:**
  * A senha definida no onboarding passa por validação estrita (mínimo 8 caracteres, letras maiúsculas, minúsculas, números e caracteres especiais) e é armazenada com hash PBKDF2-HMAC-SHA256 (100.000 iterações com salt único).
  * O aceite do Termo de Consentimento LGPD é gravado no mesmo fluxo atômico com registro de IP do cliente, timestamp UTC e versão do termo.

## Goals vs. Non-Goals

### In-Scope Goals

* **Tabela de Convites (`convites_usuario`):** Criação do modelo de dados com controle de `token_hash`, `email`, `role`, `colaborador_id`, `expira_em`, `usado_em`, `revogado` e `criado_por_usuario_id`.
* **Day-0 Autônomo:** Rotina de inicialização no `lifespan` do FastAPI baseada na variável de ambiente `INITIAL_ADMIN_EMAIL`.
* **Fluxo de Ativação Web (`/onboarding`):** Página de onboarding desacoplada do login regular, com validação de token, definição de senha forte e aceite de LGPD.
* **API de Gestão de Convites:** Endpoints protegidos para criação de convites (`POST /api/auth/invites`), validação de token público (`GET /api/auth/invites/validate`), conclusão (`POST /api/auth/invites/complete`) e reenvio exclusivo por administradores (`POST /api/auth/invites/{id}/resend`).
* **Trava de Governança Multi-Admin:** Verificação de integridade no repositório impedindo a remoção, desativação ou alteração de role de administradores quando houver apenas 2 ativos.
* **Abstração de E-mail (`EmailSenderPort`):** Porta de saída com adaptador de console (desenvolvimento) e adaptador SMTP (produção).

### Out-of-Scope Non-Goals

* **Auto-Cadastro Aberto (Self-Registration):** Criação de contas sem convite administrativo prévio é proibida.
* **Single Sign-On (SSO / SAML / OIDC / Google Workspace):** Não será implementado nesta fase; a autenticação permanece baseada em e-mail corporativo + senha PBKDF2 local.
* **Autenticação Multi-Fator (MFA/TOTP):** Fora do escopo imediato deste ticket (planejado para fase subsequente de endurecimento de segurança).
* **Bloqueio de Ponto Físico:** Nenhuma lógica de convite interfere na rotina do REP-P.

## Alternatives Weighed

* **Conta Mestre de Desenvolvedor (`dev` / `suporte`):**
  * *Rejeitado pelo autor:* Viola o princípio de não-repúdio da Portaria MTP 671/2021 e a rastreabilidade da LGPD. Criar uma credencial mestre impede a auditoria fiscal correta sobre quem aprovou ou modificou registros no PTRP.
* **First-Run Setup Wizard aberto via Web (`/setup`):**
  * *Rejeitado pelo autor:* Apresenta risco de condição de corrida (*race condition*). Se a URL for exposta antes do primeiro acesso do RH, qualquer usuário na rede poderia se registrar como administrador raiz.
* **CLI de Inicialização no Terminal:**
  * *Rejeitado pelo autor:* Mantém a dependência operacional de quem opera a infraestrutura e o terminal de comando, perpetuando o problema do desenvolvedor indispensável para tarefas rotineiras de RH.
* **Reenvio de Convites por Gestores Imediatos:**
  * *Rejeitado pelo autor:* Gestores possuem alçada apenas sobre sua equipe operacional. Permitir que gestores reemitam convites poderia permitir escalonamento de privilégios ou reativação indevida de contas administrativas. Reenvio permanece exclusivo para administradores.

## Key Decisions & Staging for Next Steps

1. **Janela de Expiração:** Convites expiram estritamente após 24 horas a partir da emissão.
2. **Autorização de Reenvio:** Apenas usuários com a role `admin` podem solicitar o reenvio de convites expirados.
3. **Mínimo de Administradores:** Regra de ouro de no mínimo 2 administradores cadastrados com e-mails corporativos nominais.
4. **Implementação Seguindo SDD:**
   - Criação da issue no GitHub (`TASK-057`).
   - Implementação da tabela `convites_usuario` e portas no backend.
   - Construção dos endpoints em `backend/routers/auth_lgpd.py` e testes automatizados (`pytest`).
   - Construção da tela de onboarding e gestão de convites no frontend React/Tailwind.
