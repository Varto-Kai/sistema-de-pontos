# Feature Specification: Segurança, LGPD e Controle de Acesso por Papéis (RBAC)

**Feature Branch**: `001-seguranca-lgpd-roles`  
**Status**: Em Clarificação (Portão de Qualidade 1 - Pendente)  
**Criado**: 2026-11-03  
**Constituição**: `.specify/memory/constitution.md`  

---

## 1. Visão Geral e Problema de Negócio

### Problema
O sistema atual permite registro de ponto e apuração, mas opera sem controle formal de autenticação, permissões granulares entre papéis (Colaborador, Gestor, Admin) e sem proteções específicas exigidas pela **LGPD (Lei nº 13.709/2018)** para dados sensíveis (biometria/foto facial e documentos de saúde/atestados com CID).

### Solução
Implementar camadas de autenticação com tokens criptográficos (JWT), segregação estrita de perfis (**RBAC**), políticas de privacidade e proteção aos dados sensíveis (minimização de biometria, mascaramento de identificadores e termo de consentimento/registro de tratamento) e proteção contra adulteração de relógio/origem de requisição.

---

## 2. Requisitos Funcionais Preliminares

- **RF-001 (Autenticação e Sessão):** Usuários devem autenticar-se via credenciais corporativas (e-mail/matrícula + senha com hash bcrypt/Argon2) recebendo token JWT com expiração e perfil de acesso.
- **RF-002 (RBAC - Colaborador):** Pode bater ponto exclusivamente em seu próprio perfil, ver seus próprios comprovantes, assinar seu próprio espelho e solicitar ajustes.
- **RF-003 (RBAC - Gestor):** Pode visualizar a folha de ponto e espelhos exclusivamente dos colaboradores sob sua supervisão direta (`gestor_id = usuario.id`). Bloqueio estrito de auto-aprovação de ajustes: solicitações de ajuste feitas pelo próprio gestor devem ser aprovadas por seu superior direto ou pelo Administrador/RH.
- **RF-004 (RBAC - Admin/RH):** Acesso irrestrito a configurações de empresa, parametrização de escalas, encerramento de competências, exportação de AFD/AEJ, integração com folha, auditoria de segurança e aprovação de ajustes de nível gerencial.
- **RF-005 (LGPD - Dados Biométricos Sensíveis & Consentimento):** O colaborador deve registrar Termo de Ciência e Consentimento para uso de biometria facial no primeiro acesso (`termo_lgpd_aceito = 1`, com carimbo de tempo e versão dos termos). Fotos biométricas são criptografadas em repouso e seu acesso é restrito ao titular e a administradores em caso de auditoria formal.
- **RF-006 (LGPD - Sigilo Médico em Atestados):** Documentos de saúde e códigos CID anexados a solicitações de ajuste são estritamente sigilosos. Gestores diretos visualizam apenas que o dia foi "Abonado por Motivo de Saúde", enquanto o CID e documento anexo permanecem visíveis exclusivamente para o médico do trabalho / RH Admin e para o colaborador titular.
- **RF-007 (Segurança - Servidor Autoritativo & Anti-Clock Tampering):** No modo online, o horário de marcação e de gravação é determinado com autoridade exclusiva pelo servidor (horário de Brasília UTC-03:00 sincronizado por NTP), ignorando o relógio local do cliente. No modo offline sincronizado (`indicador_conexao = '1'`), se a diferença entre o timestamp do dispositivo e o momento da sincronização ultrapassar a janela tolerada de ±5 minutos sem justificativa prévia de fila, o registro é aceito para não prejudicar o trabalhador conforme Portaria 671, mas etiquetado com `alerta_auditoria = 'DESVIO_RELOGIO_DETECTADO'`.

---

## 3. Casos de Borda (Edge Cases)

- **EC-001:** Colaborador tenta acessar espelho ou bater ponto de outro colaborador manipulando o ID no payload da requisição.
- **EC-002:** Gestor tenta aprovar o próprio ajuste de ponto (auto-aprovação deve ser bloqueada ou transferida para o superior).
- **EC-003:** Dispositivo móvel com relógio adiantado ou atrasado em mais de 5 minutos tentando registrar marcação em horário artificial.
- **EC-004:** Exclusão de conta ou solicitação de revogação de dados sob LGPD versus obrigação de guarda legal de 5 anos prevista na CLT/MTE.

---

## 4. Fora do Escopo (Non-Goals)

- Integração com provedores externos de Single Sign-On como SAML 2.0 / Okta / Azure AD nesta fase (utilizaremos JWT nativo com RBAC).
- Autenticação biométrica por hardware FIDO2/WebAuthn físico (manteremos reconhecimento facial por imagem e credenciais seguras).

---

## 5. Questões de Clarificação (Portão de Qualidade 1 - /grill-me)

### Clarificação 1: Autenticação e Gestão de Sessão
- **Pergunta:** Qual arquitetura de autenticação e gerenciamento de sessão você deseja adotar para proteger as APIs e identificar se o usuário é Colaborador, Gestor ou Admin?
- **Decisão do Desenvolvedor:** JWT nativo com access token de curta duração (15 min) no header `Authorization: Bearer <token>` + refresh token persistido de forma segura via Cookie HttpOnly, com rota central `/api/auth/login` e `/api/auth/refresh`.
- **Impacto na Arquitetura:** O backend passará a extrair o `sub` (ID do usuário), `empresa_id` e `role` (`admin`, `gestor`, `colaborador`) do JWT nas dependências de autorização FastAPI.

### Clarificação 2: Matriz de Permissões RBAC e Auto-Aprovação de Ajustes
- **Pergunta:** Como deve ser a regra de autorização e hierarquia para o papel de Gestor ao aprovar ajustes e visualizar espelhos?
- **Decisão do Desenvolvedor:** Segregação estrita: Gestor visualiza e aprova apenas liderados diretos vinculados ao seu ID. Auto-aprovação de ajustes é estritamente proibida pelo sistema (ajustes do próprio gestor sobem para o seu superior ou Admin). O Administrador possui controle total corporativo (gerencia escalas, exporta arquivos fiscais e audita todo o tenant).
- **Impacto na Arquitetura:** Modelagem de campo `gestor_id` na entidade de colaboradores e middleware de autorização que valida se `ajuste.colaborador_id != gestor.id` no momento da aprovação.

### Clarificação 3: Privacidade & LGPD para Dados Sensíveis (Biometria e Saúde)
- **Pergunta:** Como o sistema deve tratar o ciclo de vida dos dados sensíveis (fotos biométricas e atestados médicos com CID) para atender rigorosamente à LGPD?
- **Decisão do Desenvolvedor:** Fluxo de aceite formal do Termo de Consentimento/Ciência LGPD no primeiro login (com auditoria de aceite: timestamp e versão). Fotos biométricas criptografadas em repouso com chave da aplicação e visibilidade restrita. CID de atestados médicos oculto para gestores operacionais (visível apenas para Medicina/RH Admin e titular).
- **Impacto na Arquitetura:** Criação de tabela `termos_consentimento_lgpd`, campos de auditoria de aceite, segregação de payload de API para mascarar CID em consultas feitas por gestores de equipe.

### Clarificação 4: Prevenção de Adulteração de Relógio (Anti-Clock Tampering)
- **Pergunta:** Como o backend deve arbitrar e validar o timestamp da marcação para impedir que usuários alterem a hora do dispositivo e forjem entradas/saídas retroativas?
- **Decisão do Desenvolvedor:** O servidor é autoritativo absoluto em marcações online (o timestamp de marcação é cravado pelo relógio seguro do servidor UTC-03:00, ignorando o relógio do cliente). No modo offline, o registro é aceito mas analisado contra a janela de sincronização; desvios anômalos disparam tag de auditoria `DESVIO_RELOGIO_DETECTADO` visível para o gestor.
- **Impacto na Arquitetura:** Endpoint `/api/ponto/registrar` não aceita override arbitrário de timestamp exceto se a requisição vier com indicador offline autenticado com HMAC ou chave local de fila.

