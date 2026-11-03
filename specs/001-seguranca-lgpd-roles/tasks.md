# Tarefas de Implementação (SDD): Segurança, LGPD e Roles (RBAC)

**Feature Branch**: `001-seguranca-lgpd-roles`  
**Referência de Especificação**: `specs/001-seguranca-lgpd-roles/spec.md`  
**Referência de Plano**: `specs/001-seguranca-lgpd-roles/plan.md`  
**Status**: Pronto para Análise Cruzada (Portão 2)  

---

## Fase 1: Setup e Infraestrutura de Segurança (Fundacional)

- [x] **T001 [Setup]**: Instalar dependências de criptografia de senhas e JWT (`pyjwt`).  
  *DoD:* Script de teste gera e valida hashes e assina tokens sem erros.  
  *Bloqueia:* T002, T003.

- [x] **T002 [DB]**: Atualizar `backend/database.py` para criar tabelas `usuarios` e `termos_consentimento_lgpd`, e adicionar colunas `gestor_id` em `colaboradores` e `alerta_auditoria` em `marcacoes`.  
  *DoD:* Migração executa com integridade referencial e popula usuários padrão (Admin, Gestor e Colaborador).  
  *Depende de:* T001.

- [x] **T003 [SecurityEngine]**: Criar módulo `backend/security.py` contendo seams puros de hashing de senhas, validação de tokens JWT, extração de claims (`sub`, `role`, `empresa_id`) e geração de chaves.  
  *DoD:* Teste unitário cobre geração, expiração (15 min) e rejeição de tokens forjados/expirados.  
  *Depende de:* T001.

---

## Fase 2: Implementação de Autenticação e RBAC (User Stories P1)

- [x] **T004 [Auth API]**: Implementar endpoints de autenticação em `backend/main.py`:  
  - `POST /api/auth/login`: Valida e-mail/senha, retorna access token e define cookie seguro de refresh.  
  - `POST /api/auth/refresh`: Renova o token a partir do cookie HttpOnly.  
  - `GET /api/auth/me`: Retorna perfil, permissões e status do termo LGPD do usuário autenticado.  
  *DoD:* Login com credenciais válidas retorna 200 + token; credenciais inválidas retornam 401.  
  *Depende de:* T002, T003.

- [x] **T005 [RBAC Middleware]**: Criar dependências FastAPI `require_role(roles)` e `get_current_active_user` protegendo endpoints existentes:  
  - `POST /api/ponto/registrar`: Permitido para qualquer colaborador autenticado registrando para si mesmo.  
  - `GET /api/tratamento/...`: Colaborador comum acessa apenas seu próprio espelho; Gestor acessa sua equipe; Admin acessa todos.  
  - `GET /api/export/afd`: Restrito exclusivamente a Administradores (auditoria fiscal).  
  *DoD:* Tentativa de colaborador comum acessar AFD ou espelho de terceiros retorna 403 Forbidden.  
  *Depende de:* T004.

- [x] **T006 [Anti-Auto-Aprovação Gestor]**: Implementar regra de negócio que impede o Gestor de aprovar o próprio ajuste de ponto.  
  *DoD:* Se `gestor_id == usuario.colaborador_id`, a API rejeita a aprovação com erro 403 e instrui encaminhamento ao Admin.  
  *Depende de:* T005.

---

## Fase 3: LGPD, Proteção de Dados Sensíveis e Anti-Clock Tampering (User Stories P2)

- [x] **T007 [LGPD Consentimento]**: Implementar fluxo do Termo de Ciência e Consentimento LGPD:  
  - `POST /api/lgpd/consentimento`: Registra o aceite do usuário com timestamp, versão e IP.  
  - Bloqueio de navegação no frontend caso o usuário ainda não tenha aceito os termos obrigatórios.  
  *DoD:* Registro persistido na tabela `termos_consentimento_lgpd` e flag `termo_lgpd_aceito = 1` no usuário.  
  *Depende de:* T004.

- [x] **T008 [Sigilo Médico e Mascaramento]**: Implementar sanitização de payload nas rotas de ajustes e espelhos:  
  - Se a requisição for feita por `gestor`, o campo de justificativa oculta códigos CID e restringe visualização de anexos médicos.  
  - Mascarar CPFs retornados na interface padrão.  
  *DoD:* Requisição com token de gestor recebe motivo `"Sigilo Médico / Atestado Homologado"`; token de Admin ou titular recebe o CID integral.  
  *Depende de:* T005.

- [x] **T009 [Anti-Clock Tampering]**: Implementar servidor autoritativo de data/hora no registro de ponto online e detecção de drift superior a ±5 minutos no modo offline.  
  *DoD:* Ponto online ignora data/hora enviada no body e crava o relógio do servidor; ponto offline fora da janela de tolerância recebe flag de auditoria.  
  *Depende de:* T005.

---

## Fase 4: Interface do Usuário (Frontend RBAC & Telas de Segurança)

- [x] **T010 [UI Login & Logout]**: Criar tela de Login modal/página para autenticação de Admin, Gestor e Colaborador, com seleção rápida para demonstração de papéis.  
  *DoD:* Interface exibe o papel ativo no cabeçalho e adapta menus de acordo com o nível de acesso.  
  *Depende de:* T004.

- [x] **T011 [UI Termo LGPD]**: Criar modal de aceite do Termo de Privacidade e Biometria no primeiro acesso.  
  *DoD:* Usuário visualiza o termo de consentimento e não pode acessar as rotas de ponto sem assinar o aceite.  
  *Depende de:* T007, T010.

- [x] **T012 [UI Adaptação RBAC]**:  
  - Colaborador comum: visualiza apenas seu painel de bater ponto e seu espelho individual.  
  - Gestor: visualiza painel de aprovações da sua equipe com bloqueio de auto-aprovação.  
  - Admin: acesso livre à exportação de AFD, parametrização e auditoria completa.  
  *DoD:* Elementos visuais não autorizados ficam ocultos e chamadas indevidas são tratadas com mensagens claras.  
  *Depende de:* T005, T008, T010.
