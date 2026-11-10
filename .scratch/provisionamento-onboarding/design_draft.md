# Provisionamento de Identidades, Onboarding Corporativo & Governança Multi-Admin

* **Author:** Victor Lacerda (@Varto-Kai)
* **Status:** Draft
* **Date:** 2026-11-10

--------------------------------------------------------------------------------

## Overview

Este documento de design técnico estabelece a arquitetura e os mecanismos de ciclo de vida de identidades no sistema Kairós (REP-P / Portaria MTP nº 671/2021). Ele substitui definitivamente as credenciais estáticas de desenvolvimento por um fluxo de onboarding baseado em convites por e-mail corporativo com tokens temporários descartáveis de 24 horas, **inicialização autônoma de Day-0 com conta de setup transicional e auto-downgrade para colaborador**, uma trava arquitetural de Governança Multi-Admin (mínimo de 2 administradores corporativos ativos) e **mecanismo de migração/importação cadastral em lote compatível com o Solides Ponto**.

A solução assegura conformidade total com a Lei Geral de Proteção de Dados (LGPD) e com a Portaria MTP 671/2021, eliminando o retrabalho de recadastro manual da empresa e preservando o princípio pétreo da coleta de ponto eletrônico livre, irrestrita e desacoplada do acesso à plataforma web.

## The Problem

Atualmente, o sistema Kairós apresenta fragilidades estruturais no domínio de identidade e barreiras operacionais para a transição de sistemas legados:

1. **Dependência Crítica do Desenvolvedor (Bus Factor = 1):**
   A inicialização de instâncias depende da execução manual de scripts (`seed_data.py` ou intervenção direta no banco `pontos.db`). Na ausência da equipe de engenharia, a operação do RH não possui mecanismos autônomos para provisionar o primeiro administrador ou recuperar acessos institucionais.
2. **Presença de Credenciais Estáticas e Inseguras:**
   O schema do banco carrega senhas previsíveis e hardcoded (`admin123`, `gestor123`, `colab123`), violando práticas básicas de segurança e os requisitos de auditoria fiscal e rastreabilidade jurídica.
3. **Ausência de Governança de Continuidade Operacional (Risco de Bloqueio Unilateral):**
   Inexistência de travas que impeçam a empresa de ficar com zero administradores caso o administrador titular seja demitido, perca seu acesso ou seja inativado por engano.
4. **Vulnerabilidade de Auto-Cadastro em Sistemas de Ponto:**
   Sistemas de RH não podem tolerar auto-cadastro público irrestrito, sob pena de gerar identidades órfãs desconectadas de contratos de trabalho e jornadas homologadas pelo MTP.
5. **Atrito de Adoção e Recadastro Manual (Transição do Solides Ponto):**
   A empresa utiliza atualmente a plataforma **Solides Ponto**. Sem um mecanismo de carga e importação de dados em lote, o RH teria que recadastrar manualmente centenas de colaboradores, vínculos contratuais, matrículas, PIS, jornadas e departamentos, inviabilizando a virada do sistema ou gerando inconsistências fiscais nos relatórios da Portaria 671.

## Goals

* **G1 (Autonomia de Day-0 com Conta Transicional):** Permitir a inicialização do primeiro administrador corporativo de forma nominal (`INITIAL_ADMIN_EMAIL`) para que o desenvolvedor execute a carga inicial do Solides Ponto, convide 2 administradores do RH e realize o auto-downgrade seguro para perfil `colaborador` assim que ambos estiverem ativos.
* **G2 (Ciclo de Vida por Convite Corporativo):** Fornecer fluxo de onboarding seguro onde administradores convidam colaboradores, gestores e novos administradores por e-mail, utilizando tokens assinados de uso único com TTL de 24 horas.
* **G3 (Proteção Criptográfica de Tokens):** Garantir que tokens de convite nunca sejam persistidos em texto plano, armazenando exclusivamente seus hashes SHA-256 no banco de dados.
* **G4 (Revogação em Cascata no Reenvio):** Assegurar que ao solicitar o reenvio de um convite, todos os links pendentes anteriores daquele destinatário sejam invalidados atomicamente.
* **G5 (Governança Multi-Admin Dual-Stage com Suporte a Downgrade com N >= 3):** Implementar trava arquitetural que impeça a inativação, exclusão ou rebaixamento de administradores quando houver apenas 2 ativos no sistema, permitindo rebaixamento apenas quando houver $\ge 3$ administradores ativos.
* **G6 (Desacoplamento Regulatório do REP-P):** Manter a coleta e registro de ponto físico (NSR) 100% operacional mesmo que o trabalhador não tenha ativado sua conta web ou esteja com convite expirado.
* **G7 (Conformidade LGPD Integrada):** Capturar consentimento explícito e registrar IP, timestamp e hash do termo no exato momento da definição de senha de primeiro acesso.
* **G8 (Migração e Carga em Lote do Solides Ponto):** Fornecer mecanismo de importação cadastral estruturada (layout CSV/planilha compatível com as exportações do Solides Ponto) para dados da empresa, departamentos e colaboradores (Nome, CPF, PIS, Matrícula, E-mail, Cargo, Escala), permitindo provisionamento contratual imediato e disparo de convites em massa.

## Non-Goals

* **NG1 (Auto-Cadastro Aberto):** Não permitir criação de contas por usuários finais sem convite corporativo prévio emitido por um administrador.
* **NG2 (Federação SSO/SAML/OIDC nesta Fase):** Integração com Google Workspace, Microsoft Entra ID ou Okta não faz parte deste escopo imediato. A autenticação baseia-se em e-mail corporativo + senha PBKDF2 local.
* **NG3 (Autenticação Multifator / 2FA / TOTP):** Mecanismos de segundo fator serão implementados em etapa posterior de endurecimento de segurança da infraestrutura.
* **NG4 (Interferência na Coleta Física de Ponto):** O status do onboarding não bloqueia batidas físicas no totem, relógio ou aplicativo offline via credencial delegada.
* **NG5 (Migração de Espelhos e Tratamentos Passados do Solides):** A importação foca na integridade cadastral de trabalhadores e jornadas. Histórico fiscal pregresso de anos anteriores no Solides permanece sob guarda dos arquivos fiscais originais (AFD/AFDT).

## Open Questions

* Nenhuma pendência em aberto. A estratégia de transição da conta de setup com auto-downgrade condicionada a 3 administradores ativos foi selecionada e alinhada com o autor.

## Critical User Journeys (CUJs)

### CUJ 1: Day-0 Bootstrapping da Conta de Setup e Transição para Colaborador

* **Given**: Um banco de dados limpo sem usuários (`COUNT(usuarios) == 0`) e a variável de ambiente `INITIAL_ADMIN_EMAIL=victor.lacerda@provedor.com.br` definida no deploy.
* **When**: A aplicação FastAPI inicia e executa o `lifespan`.
* **Then**:
  1. O sistema cria o registro base preliminar para `victor.lacerda@provedor.com.br` com role `admin` e emite o token descartável de 24h.
  2. O desenvolvedor acessa `/onboarding?token=...`, define sua senha forte e aceita os termos da LGPD. O sistema entra em estado `BOOTSTRAP_PENDING`.
  3. O desenvolvedor realiza a importação da base de dados do Solides Ponto.
  4. O desenvolvedor emite convites para os dois administradores titulares do RH (`admin.rh1@provedor.com.br` e `admin.rh2@provedor.com.br`).
  5. Ambos os administradores do RH concluem o onboarding. O total de administradores ativos atinge 3 (Dev + Admin RH 1 + Admin RH 2), e o sistema transiciona para `FULLY_GOVERNED`.
  6. Como o total de administradores é 3 ($> 2$), a conta do desenvolvedor tem sua permissão alterada para `colaborador` normal (via auto-downgrade ou pelo RH), restando exatamente os 2 administradores exigidos pela governança.

### CUJ 2: Migração e Carga em Lote a partir do Solides Ponto

* **Given**: O Administrador titular autenticado no sistema Kairós com a empresa inicializada e um arquivo de exportação cadastral gerado pelo Solides Ponto (CSV/Planilha com Razão Social, CNPJ, colaboradores com Nome, CPF, PIS, Matrícula, Cargo, Jornada e E-mail corporativo).
* **When**: O Administrador realiza o upload do arquivo em `/admin/migracao/solides`.
* **Then**:
  1. O sistema valida os registros contra duplicidades de CPF, formatações fiscais e existência de jornadas.
  2. Cria ou sincroniza os colaboradores na base de dados com seus dados contratuais intactos.
  3. Apresenta uma tela de conferência prévia com o sumário da importação (Total importados, avisos de inconsistência, e-mails válidos).
  4. O Administrador aciona o botão "Disparar Convites de Primeiro Acesso em Massa".
  5. O sistema enfileira a geração de tokens descartáveis de 24h e dispara os convites por e-mail para cada colaborador importado.

### CUJ 3: Onboarding de Colaborador / Gestor Convidado

* **Given**: Um colaborador importado ou cadastrado manualmente que recebeu o e-mail de convite corporativo.
* **When**: O colaborador clica no link `/onboarding?token={TOKEN}` recebido por e-mail dentro da janela de 24 horas.
* **Then**:
  1. O frontend valida o token via `GET /api/auth/invites/validate` e exibe os dados cadastrais (Nome, Empresa, Matrícula e E-mail).
  2. O colaborador define sua senha forte (validada pelo medidor de entropia em tempo real).
  3. O colaborador revisa e aceita o Termo de Consentimento LGPD.
  4. A submissão `POST /api/auth/invites/complete` ativa a conta do usuário, vincula ao registro de colaborador, registra IP/timestamp na auditoria LGPD e invalida o token.
  5. A sessão JWT é emitida automaticamente e o usuário é redirecionado ao portal Kairós.

### CUJ 4: Reenvio de Convite Expirado com Revogação em Cascata

* **Given**: Um convite emitido há mais de 24 horas que não foi utilizado e cujo status transitou para expirado.
* **When**: O Administrador clica em "Reenviar Convite" na listagem de convites do painel administrativo (ou aciona reenvio para todos os pendentes).
* **Then**:
  1. O sistema invalida e revoga sumariamente todos os tokens anteriores emitidos para aquele e-mail (`revogado = 1`).
  2. Gera um novo token com novo prazo estrito de 24 horas e despacha novo e-mail.
  3. Caso o colaborador tente acessar o link contido no primeiro e-mail antigo, a interface retorna HTTP 410 (Gone) informando que o link foi revogado e substituído.

### CUJ 5: Governança de Bloqueio Multi-Admin

* **Given**: O sistema possui exatamente 2 administradores corporativos ativos e está em estado `FULLY_GOVERNED`.
* **When**: Um dos administradores tenta excluir, desativar ou rebaixar a permissão (role) do outro administrador (ou de si mesmo).
* **Then**:
  1. A operação é rejeitada no repositório de domínio com `MultiAdminViolationError` (HTTP 400/403).
  2. A interface exibe aviso de governança informando que a operação exige a prévia ativação de um terceiro administrador para manter a redundância institucional mínima.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Visão Arquitetural & Componentes (Clean Architecture / ADR-003)

O design adota estritamente o desacoplamento de responsabilidades e inversão de dependência (DIP):
* **Camada de Casos de Uso (`backend/domains/identidade.py` e `backend/domains/migracao.py`):** Lógica pura de negócio, validação de tokens, máquina de estados de governança, hashing criptográfico e regras de importação. Totalmente livre de dependências de FastAPI ou drivers de banco.
* **Portas de Saída (`backend/core/ports.py`):** Definição das interfaces `IdentidadeRepositoryPort` e `EmailSenderPort`.
* **Adaptadores de Infraestrutura (`backend/repositories/`, `backend/adapters/`):**
  * `SQLIdentidadeRepository`: Implementação de persistência em SQLite e PostgreSQL.
  * `ConsoleEmailSenderAdapter` & `SMTPEmailSenderAdapter`: Envio de e-mails para ambientes de desenvolvimento e produção.
* **Roteadores HTTP (`backend/routers/auth_lgpd.py` e `backend/routers/migracao.py`):** Controladores REST FastAPI para orquestração de requisições, parsing de multipart/form-data e injeção de dependências.

```mermaid
flowchart TD
    subgraph UI["Frontend (React / TanStack Query)"]
        PAGE_ONBOARD["/onboarding?token=...<br/>(OnboardingPage.tsx)"]
        PAGE_ADMIN["/admin/usuarios-convites<br/>(UserInviteManagement.tsx)"]
        PAGE_MIGRATE["/admin/migracao<br/>(SolidesImportModal.tsx)"]
    end

    subgraph API["FastAPI Routers"]
        R_AUTH["routers/auth_lgpd.py"]
        R_MIGRATE["routers/migracao.py"]
    end

    subgraph DOMAIN["Camada de Domínio Puro (Use Cases)"]
        USE_INVITE["domains/identidade.py<br/>- criar_convite()<br/>- validar_token()<br/>- concluir_onboarding()<br/>- reenviar_convite()"]
        USE_GOV["domains/identidade.py<br/>- verificar_trava_multi_admin()<br/>- executar_downgrade_setup()"]
        USE_MIGRATE["domains/migracao.py<br/>- processar_arquivo_solides()"]
    end

    subgraph PORTS["Portas de Abstração (ports.py)"]
        PORT_REPO["IdentidadeRepositoryPort"]
        PORT_EMAIL["EmailSenderPort"]
    end

    subgraph INFRA["Infraestrutura & Persistência"]
        REPO_IMPL["repositories/sql_identidade_repository.py<br/>(SQLite / PostgreSQL)"]
        EMAIL_SMTP["adapters/smtp_email_sender.py"]
        EMAIL_DEV["adapters/console_email_sender.py"]
        DB[(pontos.db / PostgreSQL)]
    end

    PAGE_ONBOARD --> R_AUTH
    PAGE_ADMIN --> R_AUTH
    PAGE_MIGRATE --> R_MIGRATE

    R_AUTH --> USE_INVITE & USE_GOV
    R_MIGRATE --> USE_MIGRATE

    USE_INVITE --> PORT_REPO & PORT_EMAIL
    USE_GOV --> PORT_REPO
    USE_MIGRATE --> PORT_REPO

    PORT_REPO --> REPO_IMPL --> DB
    PORT_EMAIL --> EMAIL_SMTP & EMAIL_DEV
```

---

### 2. Esquema de Dados e Persistência

#### 2.1. Nova Tabela: `convites_usuario`

```sql
CREATE TABLE IF NOT EXISTS convites_usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- PostgreSQL: SERIAL PRIMARY KEY
    token_hash TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'gestor', 'colaborador')),
    colaborador_id INTEGER NULL,
    expira_em TEXT NOT NULL,       -- ISO 8601 UTC
    criado_em TEXT NOT NULL,       -- ISO 8601 UTC
    usado_em TEXT NULL,            -- ISO 8601 UTC
    revogado INTEGER NOT NULL DEFAULT 0,
    criado_por_usuario_id INTEGER NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE SET NULL,
    FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_convites_token_hash ON convites_usuario(token_hash);
CREATE INDEX IF NOT EXISTS idx_convites_email_status ON convites_usuario(email, revogado, usado_em);
```

#### 2.2. Nova Tabela de Governança: `configuracoes_sistema`

```sql
CREATE TABLE IF NOT EXISTS configuracoes_sistema (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);
```

---

### 3. Motor de Migração Cadastral do Solides Ponto

O módulo `backend/domains/migracao.py` atua como motor ETL (Extract, Transform, Load) para desonerar o RH do recadastro:

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Administrador do RH
    participant UI as Painel Kairós (Frontend)
    participant API as Roteador /api/admin/migracao/solides
    participant ETL as Motor de Migração (Domain)
    participant Repo as Identidade & Colaborador Repo
    participant DB as Banco de Dados (pontos.db)

    Admin->>UI: Upload de CSV/Planilha exportada do Solides
    UI->>API: POST /api/admin/migracao/solides (multipart/form-data)
    API->>ETL: processar_arquivo_solides(file_bytes)
    ETL->>ETL: Validação de Colunas (Nome, CPF, PIS, Matrícula, Email, Jornada)
    ETL->>ETL: Higienização de CPFs (Módulo 11) e normalização de e-mails
    ETL->>Repo: Upsert Empresa & Jornadas
    ETL->>Repo: Upsert Colaboradores com dados contratuais
    Repo->>DB: Salva colaboradores em lote
    ETL-->>API: Resultado: { total, importados, inconsistencias }
    API-->>UI: Exibe Modal com Resumo da Importação
    Admin->>UI: Clica em "Disparar Convites em Massa"
    UI->>API: POST /api/auth/invites/bulk
    API->>Repo: Gera tokens descartáveis para colaboradores importados
    API-->>Admin: Confirmação de disparo dos convites por e-mail
```

---

### 4. Ciclo de Vida do Day-0 e Transição da Conta de Setup

O ciclo de vida operacional da conta de setup adota uma máquina de estados de quatro estágios:

```mermaid
stateDiagram-v2
    [*] --> ZERO_STATE: Banco vazio (0 usuários)
    ZERO_STATE --> BOOTSTRAP_PENDING: Startup com INITIAL_ADMIN_EMAIL (Dev)
    BOOTSTRAP_PENDING --> DEV_ACTIVE: Dev ativa conta via /onboarding
    DEV_ACTIVE --> DEV_ACTIVE: Dev executa migração Solides Ponto
    DEV_ACTIVE --> DEV_ACTIVE: Dev convida Admin RH 1 e Admin RH 2
    DEV_ACTIVE --> TWO_ADMINS: Admin RH 1 conclui onboarding (2 admins ativos)
    TWO_ADMINS --> THREE_ADMINS: Admin RH 2 conclui onboarding (3 admins ativos)
    THREE_ADMINS --> FULLY_GOVERNED: Dev executa downgrade para 'colaborador'
    FULLY_GOVERNED --> FULLY_GOVERNED: Bloqueio rígido ativo (admins >= 2 intransponível)
```

1. **Estágio 1 (Day-0 Setup):** O container sobe com `INITIAL_ADMIN_EMAIL=victor.lacerda@provedor.com.br`. O desenvolvedor define sua senha e aceita o termo LGPD.
2. **Estágio 2 (Carga & Emissão):** O desenvolvedor faz upload do arquivo do Solides Ponto e emite convites nominais para os dois gestores de RH.
3. **Estágio 3 (Ativação dos Admins RH):** Os dois administradores do RH ativam suas contas. O total de admins sobe para 3. O sistema transiciona formalmente para `FULLY_GOVERNED`.
4. **Estágio 4 (Downgrade do Desenvolvedor):** Com 3 administradores ativos, a rota `PATCH /api/auth/users/{id}/role` permite alterar o papel do usuário `victor.lacerda` para `colaborador` (já que $3 - 1 = 2 \ge 2$), restando a governança corporativa estável nas mãos exclusivas do RH.

---

### 5. Invariante de Governança Multi-Admin (Prevenção de Bus Factor)

O repositório `IdentidadeRepository` implementa a restrição:

```python
def validar_restricao_multi_admin(self, user_id_alvo: int, nova_role: Optional[str] = None, inativando: bool = False):
    estado_gov = self.obter_configuracao("governance_state")
    if estado_gov != "FULLY_GOVERNED":
        return  # Durante o bootstrap inicial, permite transição do setup inicial
    
    usuario_alvo = self.buscar_usuario_por_id(user_id_alvo)
    if not usuario_alvo or usuario_alvo["role"] != "admin":
        return  # Não afeta colaboradores ou gestores

    # Se a operação for rebaixar o cargo ou inativar/deletar um admin
    if inativando or (nova_role and nova_role != "admin"):
        total_admins_ativos = self.contar_admins_ativos()
        # Se restarem 2 ou menos, proíbe o downgrade/exclusão
        if total_admins_ativos <= 2:
            raise MultiAdminViolationError(
                "Operação bloqueada pela Governança Multi-Admin: O sistema exige no mínimo "
                "2 administradores ativos. Convide e ative um novo administrador antes de "
                "remover ou alterar a função deste usuário."
            )
```

---

### 6. Especificação dos Contratos de API (Endpoints REST)

| Método | Endpoint | Autenticação / RBAC | Payload / Query | Resposta de Sucesso | Descrição |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/auth/invites/validate` | Pública | `?token={raw_token}` | `200 OK` + dados cadastrais | Valida vigência do token e exibe dados para formulário |
| `POST` | `/api/auth/invites/complete` | Pública | `{ token, senha, confirmacao_senha, termo_lgpd_versao }` | `200 OK` + JWT tokens | Registra senha, grava termo LGPD e conclui onboarding |
| `POST` | `/api/auth/invites` | Exige `admin` | `{ email, role, colaborador_id }` | `201 Created` + resumo do convite | Emite novo convite individual |
| `POST` | `/api/auth/invites/{id}/resend` | Exige `admin` | N/A | `200 OK` + novo prazo 24h | Revoga anteriores e reenvia novo link |
| `GET` | `/api/auth/invites` | Exige `admin` | `?status=...&page=...` | `200 OK` + lista paginada | Tabela de gestão de convites com badges |
| `POST` | `/api/auth/invites/bulk` | Exige `admin` | `{ colaborador_ids: [...] }` | `200 OK` + total disparado | Emissão em lote após importação |
| `POST` | `/api/admin/migracao/solides` | Exige `admin` | Multipart CSV / XLSX | `200 OK` + relatório de carga | Importação de cadastro do Solides Ponto |
| `PATCH` | `/api/auth/users/{id}/role` | Exige `admin` | `{ "nova_role": "colaborador" }` | `200 OK` + status atualizado | Altera role (aplica trava Multi-Admin se `admins <= 2`) |

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative 1: Conta Mestre Fixa de Desenvolvedor Não-Nominal (`dev` / `suporte`)
* **Pros:** Simplicidade de implementação imediata; acesso garantido para a equipe técnica sem necessidade de fluxos adicionais de provisionamento.
* **Cons:** Violação frontal do princípio de não-repúdio da Portaria MTP 671/2021 e da rastreabilidade da LGPD. Uma conta genérica impede a auditoria fiscal sobre quem realizou tratamentos no PTRP e cria uma credencial estática de alto privilégio sujeita a vazamentos.
* **Reason for Rejection:** *Rejected by author:* Substituída pela Opção 1 aprovada (conta nominal transicional de setup com auto-downgrade para colaborador após ativação de 2 admins de RH).

### Alternative 2: First-Run Setup Wizard Aberto na Web (`/setup`)
* **Pros:** Experiência de instalação intuitiva para usuários leigos sem necessidade de variáveis de ambiente.
* **Cons:** Risco severo de condição de corrida (*race condition*). Se a URL for exposta na rede ou internet antes do primeiro acesso do RH, qualquer terceiro pode acessar e se cadastrar como Administrador Titular, sequestrando a instância.
* **Reason for Rejection:** *Rejected by author:* Inseguro para ambientes em nuvem ou redes corporativas abertas sem controle de perímetro no Day-0.

### Alternative 3: CLI de Inicialização Exclusiva no Terminal
* **Pros:** Alta segurança e controle técnico sobre quem executa a inicialização no servidor.
* **Cons:** Perpetua a dependência operacional ("bus factor = 1"). O RH não opera terminais SSH ou linhas de comando, tornando o desenvolvedor indispensável a cada novo deploy ou reinicialização.
* **Reason for Rejection:** *Rejected by author:* O objetivo principal da iniciativa é a independência operacional da equipe de RH.

### Alternative 4: Reenvio de Convites Permitido para Gestores
* **Pros:** Descentralização operacional, permitindo que líderes de equipe resolvam pendências de seus liderados sem acionar o RH.
* **Cons:** Risco de escalonamento indevido de privilégios e emissão de links para contas que não pertencem ao departamento do gestor. Dificuldade de auditar se o gestor possui alçada para alterar e-mails corporativos.
* **Reason for Rejection:** *Rejected by author:* Gestores possuem alçada apenas sobre a jornada operacional; a gestão de identidades e acessos institucionais é prerrogativa exclusiva de administradores.

### Alternative 5: Recadastro Manual sem Módulo de Migração
* **Pros:** Nenhuma necessidade de implementar o motor ETL e parsers de planilhas.
* **Cons:** Centenas de horas de trabalho manual para o RH, risco elevado de erros de digitação em CPFs, PIS e jornadas contratuais, inviabilizando a virada do sistema a partir do Solides Ponto.
* **Reason for Rejection:** *Rejected by author:* A migração fluida do Solides Ponto é condição mandatória para adoção do software pela empresa.

--------------------------------------------------------------------------------

## Non-Functional Requirements

### 1. Segurança e Criptografia
* **Hashing de Senha:** PBKDF2-HMAC-SHA256 com 100.000 iterações e salt aleatório de 16 bytes.
* **Proteção contra Enumeração e Timing Attacks:** A validação de tokens utiliza tempo constante (`secrets.compare_digest`) e o login contra e-mails inexistentes executa hash sintético (`dummy_hash`) para mitigar ataques de temporização.
* **Taxa de Requisições (Rate Limiting):** A rota pública `/api/auth/invites/complete` e `/api/auth/invites/validate` são protegidas por `RateLimiter` em memória (máximo de 5 tentativas consecutivas por IP/token).

### 2. Desempenho e Concorrência
* **Processamento de Carga em Lote:** O parser de CSV do Solides processa até 5.000 registros em menos de 1,5 segundos utilizando batch inserts e transações atômicas no banco de dados.
* **Despacho Assíncrono de E-mails:** Em produção, o envio de e-mails em lote não bloqueia a requisição HTTP, utilizando background tasks ou filas locais.

### 3. Auditoria e Rastreabilidade LGPD
* Toda emissão, reenvio, expiração e conclusão de convite grava um evento na tabela `auditoria_lgpd` contendo o ID do usuário responsável (ou `SYSTEM_BOOTSTRAP`), endereço IP, timestamp UTC e metadados da operação.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Esta seção enumera categoricamente todos os arquivos que serão criados ou modificados, fornecendo a justificativa arquitetural e o escopo exato de mudanças para viabilizar a implementação direta e sem ambiguidades.

### Target Files to Create/Modify

#### 1. `backend/database.py` (Modify)
* **Type / Scope:** Schemas SQL e Persistência Relacional (SQLite & PostgreSQL).
* **Proposed Changes:**
  * Declarar e executar a criação da tabela `convites_usuario` com os campos `id`, `token_hash`, `email`, `role`, `colaborador_id`, `expira_em`, `criado_em`, `usado_em`, `revogado` e `criado_por_usuario_id`.
  * Declarar e executar a criação da tabela `configuracoes_sistema` (`chave`, `valor`, `atualizado_em`).
  * Criar índices `idx_convites_token_hash` e `idx_convites_email_status`.
  * Condicionar os inserts de seeds de usuários estáticos (`admin123`, `gestor123`, `colab123`) estritamente a `ENVIRONMENT == "development"`, bloqueando sua inserção caso `ENVIRONMENT == "production"`.

#### 2. `backend/core/ports.py` (Modify)
* **Type / Scope:** Interfaces e Portas Hexagonais (DIP / Clean Architecture).
* **Proposed Changes:**
  * Definir o protocolo `EmailSenderPort` com assinatura:
    `def enviar_email_convite(self, destinatario: str, nome: str, link_onboarding: str, expira_em_horas: int) -> bool: ...`
  * Expandir `IdentidadeRepositoryPort` com os métodos:
    * `criar_convite(self, convite_data: dict) -> int`
    * `buscar_convite_por_hash(self, token_hash: str) -> Optional[dict]`
    * `revogar_convites_por_email(self, email: str) -> int`
    * `marcar_convite_usado(self, convite_id: int) -> None`
    * `listar_convites(self, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[dict]`
    * `contar_admins_ativos(self) -> int`
    * `atualizar_role_usuario(self, user_id: int, nova_role: str) -> None`
    * `obter_configuracao(self, chave: str) -> Optional[str]`
    * `salvar_configuracao(self, chave: str, valor: str) -> None`

#### 3. `backend/core/exceptions.py` (Modify)
* **Type / Scope:** Hierarquia de Exceções de Domínio.
* **Proposed Changes:**
  * Criar `ConviteInvalidoError(DomainError)` (HTTP 400).
  * Criar `ConviteExpiradoError(DomainError)` (HTTP 410 Gone).
  * Criar `MultiAdminViolationError(DomainError)` (HTTP 403 Forbidden).
  * Criar `MigracaoFormatoInvalidoError(DomainError)` (HTTP 422 Unprocessable Entity).

#### 4. `backend/domains/identidade.py` (Modify)
* **Type / Scope:** Casos de Uso Puros do Domínio de Identidade e RBAC.
* **Proposed Changes:**
  * `solicitar_criacao_convite(req, admin_user, repo, email_sender)`: Valida se o e-mail já existe; gera token `secrets.token_urlsafe(32)`; calcula SHA-256; persiste convite com 24h de TTL; despacha link via `email_sender`.
  * `validar_token_convite(raw_token, repo)`: Calcula SHA-256; busca convite; valida se não está revogado, se `usado_em` é nulo e se `expira_em > NOW()`; retorna dados cadastrais do colaborador associado.
  * `concluir_onboarding_convite(req, repo, client_ip)`: Valida token; valida força da senha; gera hash PBKDF2; cria ou ativa registro em `usuarios`; associa `colaborador_id`; grava consentimento LGPD na trilha de auditoria; marca convite como usado; se `admins >= 2`, atualiza `governance_state` para `FULLY_GOVERNED`.
  * `reenviar_convite(convite_id, admin_user, repo, email_sender)`: Busca convite original; revoga todos os convites anteriores daquele e-mail (`revogado = 1`); gera novo token de 32 bytes com prazo renovado de 24h; reenvia e-mail.
  * `alterar_role_usuario(user_id_alvo, nova_role, admin_user, repo)`: Aplica a trava `validar_restricao_multi_admin()` antes de executar o update. Permite o auto-downgrade do setup apenas se `contar_admins_ativos() >= 3`.

#### 5. `backend/domains/migracao.py` (Create)
* **Type / Scope:** Motor de Extração, Validação e Carga (ETL) do Solides Ponto.
* **Proposed Changes:**
  * `processar_arquivo_solides(file_bytes, nome_arquivo, repo)`:
    * Parser de fluxos binários para CSV (delimitadores `,` ou `;`) e XLSX.
    * Mapeamento de colunas canônicas do Solides Ponto: Nome, CPF, PIS, Matrícula, Email, Data de Admissão, Cargo, Jornada.
    * Sanitização e validação de CPFs usando algoritmo de Módulo 11 da Receita Federal.
    * Validação de formato de PIS e higienização de e-mails corporativos.
    * Criação e atualização de registros de `Colaborador` e `Jornada` no repositório.
    * Retorno de sumário estruturado: `{ total_linhas, processados_sucesso, inconsistencias: [{ linha, motivo }] }`.
  * `disparar_convites_em_massa(colaborador_ids, repo, email_sender, admin_user)`: Emissão sequencial ou assíncrona de convites para os colaboradores importados que ainda não possuem credencial ativa.

#### 6. `backend/adapters/email_sender.py` (Create)
* **Type / Scope:** Adaptadores Concretos de Saída (Infraestrutura).
* **Proposed Changes:**
  * `ConsoleEmailSenderAdapter`: Implementação padrão de desenvolvimento. Formata um banner limpo no stdout contendo destinatário, data de expiração e URL completa de ativação.
  * `SMTPEmailSenderAdapter`: Implementação de produção via `smtplib` e `email.mime`, com suporte a STARTTLS, autenticação segura e variáveis de ambiente (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`).

#### 7. `backend/repositories/sql_identidade_repository.py` (Modify)
* **Type / Scope:** Adaptador de Repositório SQL Concreto.
* **Proposed Changes:**
  * Implementar todas as queries SQL parametrizadas para as operações de `convites_usuario`, `configuracoes_sistema` e `atualizar_role_usuario`.

#### 8. `backend/routers/auth_lgpd.py` (Modify)
* **Type / Scope:** Controladores de API REST FastAPI.
* **Proposed Changes:**
  * `GET /api/auth/invites/validate`: Endpoint público com rate limit para conferência de token no carregamento da tela de onboarding.
  * `POST /api/auth/invites/complete`: Endpoint público para submissão de senha e termo LGPD.
  * `POST /api/auth/invites`: Endpoint protegido por `require_role(["admin"])` para emissão individual.
  * `POST /api/auth/invites/{id}/resend`: Endpoint protegido por `require_role(["admin"])` para reenvio.
  * `GET /api/auth/invites`: Endpoint protegido por `require_role(["admin"])` para listagem paginada e filtros de status.
  * `POST /api/auth/invites/bulk`: Endpoint protegido por `require_role(["admin"])` para disparo em lote pós-migração.
  * `PATCH /api/auth/users/{id}/role`: Endpoint protegido por `require_role(["admin"])` para alteração de cargo e auto-downgrade.

#### 9. `backend/routers/migracao.py` (Create)
* **Type / Scope:** Controlador REST de Migração.
* **Proposed Changes:**
  * `POST /api/admin/migracao/solides`: Endpoint multipart/form-data restrito a administradores para upload de CSV/XLSX e retorno do relatório de migração.

#### 10. `backend/main.py` (Modify)
* **Type / Scope:** Configuração da Aplicação FastAPI e Eventos de Ciclo de Vida.
* **Proposed Changes:**
  * Registrar o roteador `migracao.router`.
  * Na função `@asynccontextmanager async def lifespan(app: FastAPI)`:
    * Executar `init_db()`.
    * Checar `repo.contar_usuarios_ativos()`. Se for 0 e a variável `INITIAL_ADMIN_EMAIL` estiver preenchida:
      * Executar o caso de uso de criação do convite de Day-0 para a conta de setup nominal.
      * Despachar e-mail e emitir log no console com a URL de ativação.

#### 11. `frontend/src/features/auth/pages/OnboardingPage.tsx` (Create)
* **Type / Scope:** Página SPA React de Ativação do Primeiro Acesso.
* **Proposed Changes:**
  * Rota `/onboarding?token=...`.
  * Chamada `GET /api/auth/invites/validate` usando TanStack Query.
  * Layout Kairós: Cartão centralizado `rounded-2xl`, tipografia `Syne` no título e `Plus Jakarta Sans` nos campos.
  * Exibição em modo somente leitura dos dados: Nome, E-mail Corporativo, Empresa e Matrícula.
  * Inputs de Nova Senha e Confirmação de Senha com medidor visual de entropia e checklist de segurança em tempo real.
  * Caixa de visualização do Termo de Consentimento LGPD com checkbox mandatório.
  * Submissão via mutação `POST /api/auth/invites/complete` e redirecionamento com login automático.

#### 12. `frontend/src/features/admin/pages/UserInviteManagement.tsx` (Create)
* **Type / Scope:** Interface de Gestão de Convites e Governança Multi-Admin.
* **Proposed Changes:**
  * Tabela com paginação: Destinatário, Cargo/Perfil, Data de Emissão, Expiração (com indicador dinâmico de horas restantes), Status (`PENDENTE`, `EXPIRADO`, `CONCLUÍDO`, `REVOGADO`).
  * Botão de "Reenviar Convite" (visível apenas para admins).
  * Ação de Auto-Downgrade / Alteração de Perfil com diálogo explicativo sobre o limiar de 2 administradores.
  * Banner de Governança:
    * Quando em `BOOTSTRAP_PENDING`: Card de aviso alertando sobre a necessidade de convidar o 2º administrador.
    * Quando em `FULLY_GOVERNED`: Ícone de cadeado e tooltip de bloqueio nos botões de exclusão caso haja apenas 2 admins ativos.

#### 13. `frontend/src/features/admin/components/SolidesMigrationModal.tsx` (Create)
* **Type / Scope:** Componente Modal de Importação Cadastral.
* **Proposed Changes:**
  * Interface drag-and-drop para arquivos `.csv` e `.xlsx`.
  * Resumo prévio pós-upload: Total de linhas, colaboradores válidos identificados e alertas de inconsistência.
  * Ação de execução com opção de checkbox: "Disparar convites de ativação por e-mail automaticamente após a carga".

#### 14. `frontend/src/App.tsx` (Modify)
* **Type / Scope:** Roteamento Principal da Aplicação React.
* **Proposed Changes:**
  * Declarar rota pública `/onboarding` desacoplada do layout autenticado.
  * Declarar rotas administrativas `/admin/convites` e `/admin/migracao` integradas ao painel de administração.

#### 15. `tests/unit/test_convites_domain.py` (Create)
* **Type / Scope:** Testes Unitários de Domínio (pytest).
* **Proposed Changes:**
  * Teste de cálculo e validação do TTL de 24 horas.
  * Teste de revogação em cascata de tokens anteriores ao reenviar.
  * Teste de bloqueio de violação de governança Multi-Admin (proibição de remoção com 2 admins).
  * Teste do fluxo de auto-downgrade (sucesso com 3 admins ativos, erro com 2 admins ativos).
  * Teste de validação de entropia e complexidade de senhas.

#### 16. `tests/unit/test_solides_migracao.py` (Create)
* **Type / Scope:** Testes Unitários de Migração ETL (pytest).
* **Proposed Changes:**
  * Teste de parsing com layout de colunas do Solides Ponto.
  * Teste de sanitização de CPFs (rejeição de CPFs inválidos ou incompletos).
  * Teste de mapeamento de escalas e dados contratuais.

#### 17. `tests/integration/test_onboarding_lifecycle.py` (Create)
* **Type / Scope:** Testes de Integração de API (pytest / TestClient).
* **Proposed Changes:**
  * Teste do bootstrapping Day-0 no startup do FastAPI via `TestClient`.
  * Teste do ciclo completo de ativação com gravação imutável em `auditoria_lgpd`.
  * Teste do ciclo de vida completo da Opção 1: Dev onboards $\rightarrow$ importa base $\rightarrow$ convida 2 admins de RH $\rightarrow$ ambos ativam $\rightarrow$ Dev executa downgrade para colaborador com sucesso.
  * Teste de bloqueio ao tentar usar token revogado ou expirado (HTTP 410).
  * Teste da trava de deleção/downgrade quando restam 2 admins (HTTP 403).

---

### Verification Plan

#### 1. Execução de Testes Automatizados
```bash
pytest tests/unit/test_convites_domain.py tests/unit/test_solides_migracao.py -v
pytest tests/integration/test_onboarding_lifecycle.py -v
```
*Critério de Sucesso:* 100% dos testes unitários e de integração executados com status `PASSED` e cobertura sobre todas as ramificações de erro (tokens expirados, duplicidade e governança).

#### 2. Validação da Higienização da Base de Dados
```bash
python reset_ambiente.py
```
*Critério de Sucesso:* A execução de `reset_ambiente.py` deve restaurar o banco `pontos.db` para o estado de schema homologado sem deixar registros resíduos de teste.

#### 3. Validação do Build do Frontend
```bash
npm run build
```
*Critério de Sucesso:* Compilação limpa sem erros de tipagem TypeScript ou quebras de CSS Tailwind.

--------------------------------------------------------------------------------

*Drafted with EGM*
