# Provisionamento de Identidades, Onboarding Corporativo & Governança Multi-Admin

* **Author:** Victor Lacerda (@Varto-Kai)
* **Status:** Approved (Stage 9 Implementation Readiness Complete)
* **Date:** 2026-11-10

--------------------------------------------------------------------------------

## Overview

Este documento de design técnico estabelece a arquitetura e os mecanismos de ciclo de vida de identidades no sistema Kairós, operando como REP-P (*Registrador Eletrônico de Ponto por Programa* conforme a Portaria MTP nº 671/2021). Ele substitui definitivamente as credenciais estáticas de desenvolvimento por um fluxo de onboarding baseado em convites por e-mail corporativo com tokens temporários descartáveis (24 horas para administradores, 48 horas para gestores e 7 dias para colaboradores), **inicialização autônoma de Day-0 com conta de setup transicional e descomissionamento seguro**, uma trava arquitetural de Governança Multi-Admin (mínimo de 2 administradores corporativos ativos com proteção anti-TOCTOU) e **mecanismo de migração/importação cadastral em lote resiliente compatível com o Solides Ponto**.

A solução assegura conformidade total com a Lei Geral de Proteção de Dados (LGPD - Lei nº 13.709/2018) e com as exigências de não-repúdio fiscal da Portaria MTP 671/2021, eliminando o retrabalho de recadastro manual da empresa e preservando o princípio pétreo da coleta de ponto eletrônico livre, irrestrita e desacoplada do acesso à plataforma web.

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
   A empresa utiliza atualmente a plataforma **Solides Ponto**. Sem um mecanismo de carga e importação de dados em lote, o RH teria que recadastrar manualmente centenas de colaboradores, vínculos contratuais, matrículas, PIS (*Programa de Integração Social*), jornadas e departamentos, inviabilizando a virada do sistema ou gerando inconsistências fiscais nos relatórios do PTRP (*Programa de Tratamento de Registro de Ponto*) e arquivos de auditoria da Portaria 671.

## Goals

* **G1 (Autonomia de Day-0 com Conta Transicional):** Permitir a inicialização do primeiro administrador corporativo de forma nominal (`INITIAL_ADMIN_EMAIL`) criando unicamente o registro em `convites_usuario` no boot, para que o desenvolvedor execute a carga inicial do Solides Ponto, convide 2 administradores do RH e realize o descomissionamento seguro da conta de setup assim que ambos estiverem ativos.
* **G2 (Ciclo de Vida por Convite Corporativo com TTL Diferenciado):** Fornecer fluxo de onboarding seguro onde administradores convidam colaboradores, gestores e novos administradores por e-mail, utilizando tokens assinados de uso único com TTL escalonado: **24 horas para `admin`**, **48 horas para `gestor`** e **7 dias para `colaborador`** (com auto-serviço de reenvio blind response e cooldown de 15 minutos na expiração).
* **G3 (Proteção Criptográfica de Tokens):** Garantir que tokens de convite nunca sejam persistidos em texto plano, armazenando exclusivamente seus hashes SHA-256 no banco de dados.
* **G4 (Revogação em Cascata no Reenvio):** Assegurar que ao solicitar o reenvio de um convite, todos os links pendentes anteriores daquele destinatário sejam invalidados atomicamente.
* **G5 (Governança Multi-Admin Matemática com Proteção Anti-TOCTOU):** Implementar trava arquitetural que aplique bloqueio pessimista relacional (`SELECT ... FOR UPDATE`) e valide diretamente a projeção pós-operação `(total_admins_ativos - 1) < 2`, impedindo qualquer condição de corrida de exclusão concorrente que deixe menos de 2 administradores ativos no sistema.
* **G6 (Desacoplamento Regulatório do REP-P):** Manter a coleta e registro de ponto físico via NSR (*Número Sequencial de Registro*) 100% operacional mesmo que o trabalhador não tenha ativado sua conta web ou esteja com convite expirado.
* **G7 (Conformidade LGPD Integrada):** Capturar consentimento explícito e registrar IP, timestamp e hash do termo no exato momento da definição de senha de primeiro acesso via porta de auditoria.
* **G8 (Migração e Carga em Lote Resiliente do Solides Ponto com Disparo Assíncrono):** Fornecer mecanismo de importação cadastral com suporte a múltiplos encodings (`utf-8-sig`, `utf-8`, `cp1252`), formatos CSV e XLSX (`openpyxl`), aliases flexíveis de colunas, isolamento de falhas por linha e despacho assíncrono de convites em lote com polling de progresso (`202 Accepted`).

## Non-Goals

* **NG1 (Auto-Cadastro Aberto):** Não permitir criação de contas por usuários finais sem convite corporativo prévio emitido por um administrador.
* **NG2 (Federação SSO/SAML/OIDC nesta Fase):** Integração com Google Workspace, Microsoft Entra ID ou Okta não faz parte deste escopo imediato. A autenticação baseia-se em e-mail corporativo + senha PBKDF2 local.
* **NG3 (Autenticação Multifator / 2FA / TOTP):** Mecanismos de segundo fator serão implementados em etapa posterior de endurecimento de segurança da infraestrutura.
* **NG4 (Interferência na Coleta Física de Ponto):** O status do onboarding não bloqueia marcações presenciais de ponto no REP-P físico, totem ou aplicativo offline via credencial delegada.
* **NG5 (Migração de Espelhos e Tratamentos Passados do Solides):** A importação foca na integridade cadastral de trabalhadores e jornadas. Histórico fiscal pregresso de anos anteriores no Solides permanece sob guarda dos arquivos fiscais originais AFD (*Arquivo-Fonte de Dados*), AFDT (*Arquivo-Fonte de Dados Tratados*) e AEJ (*Arquivo Eletrônico de Jornada*).

## Open Questions

* Nenhuma pendência em aberto.

## Critical User Journeys (CUJs)

### CUJ 1: Day-0 Bootstrapping da Conta de Setup e Descomissionamento Seguro

* **Given**: Um banco de dados limpo sem usuários (`COUNT(usuarios) == 0`) e a variável de ambiente `INITIAL_ADMIN_EMAIL=victor.lacerda@provedor.com.br` definida no deploy.
* **When**: A aplicação FastAPI inicia e executa o `lifespan`.
* **Then**:
  1. O sistema verifica a ausência de usuários ativos e de convites pendentes para aquele e-mail; cria **estritamente um registro em `convites_usuario`** com `colaborador_id = NULL`, `role = 'admin'` e emite o token descartável de 24h (nenhum registro é criado prematuramente na tabela `usuarios`).
  2. O desenvolvedor acessa `/onboarding?token=...`, define sua senha forte e aceita os termos da LGPD. A requisição `POST /api/auth/invites/complete` instancia o usuário em `usuarios`, marca o convite como usado e o sistema passa a operar em modo `BOOTSTRAP`.
  3. O desenvolvedor realiza a importação da base de dados do Solides Ponto.
  4. O desenvolvedor emite convites para os dois administradores titulares do RH (`admin.rh1@provedor.com.br` e `admin.rh2@provedor.com.br`).
  5. Ambos os administradores do RH concluem o onboarding. O total de administradores ativos atinge 3 (Dev + Admin RH 1 + Admin RH 2), e o sistema entra em `FULLY_GOVERNED`.
  6. Com 3 administradores ativos, a conta de setup do desenvolvedor pode ser descomissionada de forma segura (inativação `ativo = 0` via `DELETE /api/auth/users/{id}`), restando exatamente os 2 administradores corporativos exigidos pela governança.

### CUJ 2: Migração e Carga em Lote a partir do Solides Ponto com Disparo Assíncrono

* **Given**: O Administrador titular autenticado no sistema Kairós com a empresa inicializada e um arquivo de exportação cadastral gerado pelo Solides Ponto (CSV com encoding Windows-1252 ou UTF-8, ou XLSX, contendo Razão Social, CNPJ, e colaboradores com Nome, CPF, PIS, Matrícula, Cargo, Jornada e E-mail corporativo).
* **When**: O Administrador realiza o upload do arquivo em `/admin/migracao/solides`.
* **Then**:
  1. O motor ETL detecta automaticamente o encoding e normaliza os cabeçalhos de coluna via dicionário de sinônimos.
  2. O sistema executa upsert dos colaboradores válidos na base de dados com seus dados contratuais intactos via `MigracaoRepositoryPort`. Linhas inconsistentes (ex: CPF inválido) são isoladas em um sumário com número de linha e motivo.
  3. Apresenta uma tela de conferência prévia com o sumário da importação (Total importados com sucesso, avisos de inconsistência, e-mails válidos).
  4. O Administrador aciona o botão "Disparar Convites em Massa".
  5. A requisição `POST /api/auth/invites/bulk` enfileira a tarefa assíncrona em background e retorna imediatamente `202 Accepted` com `{ "batch_id": "...", "total": N }`.
  6. O frontend realiza polling em `GET /api/auth/invites/bulk/{batch_id}` exibindo uma barra de progresso em tempo real conforme os e-mails são despachados com throttling (25/s), evitando timeouts de gateway HTTP.

### CUJ 3: Onboarding de Colaborador Convidado com Auto-Serviço de Reenvio

* **Given**: Um colaborador importado que recebeu o e-mail de convite corporativo.
* **When**: O colaborador clica no link `/onboarding?token={TOKEN}` recebido por e-mail:
  * *Cenário A (Dentro da janela de 7 dias):* O frontend valida o token via `GET /api/auth/invites/validate`, exibe dados cadastrais, coleta senha forte e aceite LGPD, concluindo a ativação com login automático via `POST /api/auth/invites/complete`.
  * *Cenário B (Após a janela de 7 dias - Link Expirado):* A chamada `GET /api/auth/invites/validate` retorna HTTP 410 com payload estruturado `{"detail": "Convite expirado", "email": "colab@provedor.com.br", "status": "expirado"}`. A interface exibe o botão "Reenviar novo link para meu e-mail". Ao clicar, o frontend submete `POST /api/auth/invites/resend-self` com `{ "email": "colab@provedor.com.br" }` (ou `{ "token": "..." }`), que aplica cooldown de 15 minutos, renova o token por mais 7 dias e retorna resposta opaca (*blind response* `200 OK`).

### CUJ 4: Reenvio Manual Administrativo com Revogação em Cascata

* **Given**: Um convite pendente na listagem de convites do painel administrativo (`/admin/convites`).
* **When**: O Administrador clica em "Reenviar Convite".
* **Then**:
  1. O sistema invalida e revoga sumariamente todos os tokens anteriores emitidos para aquele e-mail (`revogado = 1`).
  2. Gera um novo token com prazo renovado e despacha novo e-mail.
  3. Caso o colaborador tente acessar o link contido no e-mail antigo, a interface retorna HTTP 410 (Gone) orientando a utilizar o link mais recente.

### CUJ 5: Governança de Bloqueio Multi-Admin com Proteção Anti-TOCTOU

* **Given**: O sistema possui exatamente 2 administradores corporativos ativos em estado `FULLY_GOVERNED`.
* **When**:
  * *Tentativa Concorrente de Exclusão (Cenário TOCTOU):* Dois administradores tentam desativar um ao outro simultaneamente em requisições paralelas. Ambas as transações requisitam bloqueio pessimista (`SELECT id FROM usuarios WHERE role = 'admin' AND ativo = 1 FOR UPDATE`). A primeira transação obtém o lock, verifica que `(2 - 1) < 2` e é rejeitada com `MultiAdminViolationError` (HTTP 403). A segunda transação, ao ser executada em seguida, também é rejeitada com HTTP 403. O quórum mínimo de 2 administradores permanece intacto e imune a condições de corrida.
  * *Cenário de Desastre (Ambos os admins perdem acesso):* A equipe de infraestrutura com acesso direto ao host executa `python tools/break_glass_admin.py --email admin.novo@provedor.com.br`, gerando credencial emergencial com registro compulsório em `auditoria_lgpd`.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Visão Arquitetural & Componentes (Clean Architecture / [ADR-003](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/adr/ADR-003-clean-architecture-dip-ports.md))

O design adota estritamente o desacoplamento de responsabilidades e inversão de dependência estabelecidos em [ADR-003-clean-architecture-dip-ports.md](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/adr/ADR-003-clean-architecture-dip-ports.md):
* **Camada de Casos de Uso (`backend/domains/identidade.py` e `backend/domains/migracao.py`):** Lógica pura de negócio, validação de tokens, máquina de estados de governança, hashing criptográfico e regras de importação. Totalmente livre de dependências de frameworks web (FastAPI) ou drivers de banco (SQLAlchemy/psycopg2).
* **Portas de Saída (`backend/core/ports.py`):** Definição das interfaces `IdentidadeRepositoryPort`, `MigracaoRepositoryPort`, `AuditoriaRepositoryPort` e `EmailSenderPort`.
* **Adaptadores de Infraestrutura (`backend/repositories/`, `backend/adapters/`):**
  * As implementações concretas de persistência estendem `SqlIdentidadeRepository` e `SqlMigracaoRepository` diretamente em `backend/repositories/sql_repositories.py` (mantendo a coesão do repositório modular existente) e são expostas via `backend/repositories/__init__.py`.
  * `ConsoleEmailSenderAdapter` & `SMTPEmailSenderAdapter`: Envio de e-mails para desenvolvimento (console) e produção (SMTP com throttling assíncrono).
* **Roteadores HTTP (`backend/routers/auth_lgpd.py` e `backend/routers/migracao.py`):** Controladores REST FastAPI para orquestração de requisições, parsing de multipart/form-data e injeção de dependências via `Depends()`.

```mermaid
flowchart TD
    subgraph UI["Frontend (React / TanStack Query)"]
        PAGE_ONBOARD["/onboarding?token=...<br/>(OnboardingPage.tsx)"]
        PAGE_ADMIN["/admin/convites<br/>(UserInviteManagement.tsx)"]
        PAGE_MIGRATE["/admin/migracao<br/>(SolidesMigrationModal.tsx)"]
    end

    subgraph API["FastAPI Routers"]
        R_AUTH["routers/auth_lgpd.py"]
        R_MIGRATE["routers/migracao.py"]
    end

    subgraph DOMAIN["Camada de Domínio Puro (Use Cases)"]
        USE_INVITE["domains/identidade.py<br/>- criar_convite()<br/>- validar_token()<br/>- concluir_onboarding()<br/>- reenviar_convite()<br/>- autosservico_reenvio()<br/>- criar_lote_convites()<br/>- processar_envio_lote_convites()"]
        USE_GOV["domains/identidade.py<br/>- verificar_trava_multi_admin()<br/>- descomissionar_conta_setup()"]
        USE_MIGRATE["domains/migracao.py<br/>- processar_arquivo_solides()"]
    end

    subgraph PORTS["Portas de Abstração (ports.py)"]
        PORT_REPO["IdentidadeRepositoryPort<br/>(inclui auditoria LGPD e lotes)"]
        PORT_MIGRATE["MigracaoRepositoryPort"]
        PORT_EMAIL["EmailSenderPort"]
    end

    subgraph INFRA["Infraestrutura & Persistência (sql_repositories.py)"]
        REPO_IMPL["repositories/sql_repositories.py<br/>- SqlIdentidadeRepository<br/>- SqlMigracaoRepository"]
        EMAIL_SMTP["adapters/smtp_email_sender.py (com Throttling)"]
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
    USE_MIGRATE --> PORT_MIGRATE & PORT_REPO

    PORT_REPO --> REPO_IMPL --> DB
    PORT_MIGRATE --> REPO_IMPL --> DB
    PORT_EMAIL --> EMAIL_SMTP & EMAIL_DEV
```

---

### 2. Esquema de Dados e Persistência

#### 2.1. Nova Tabela: `convites_usuario`

```sql
CREATE TABLE IF NOT EXISTS convites_usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- PostgreSQL: SERIAL PRIMARY KEY
    token_hash TEXT NOT NULL UNIQUE,      -- Índice B-Tree único automático
    email TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'gestor', 'colaborador')),
    colaborador_id INTEGER NULL,
    expira_em TEXT NOT NULL,              -- ISO 8601 UTC
    criado_em TEXT NOT NULL,              -- ISO 8601 UTC
    usado_em TEXT NULL,                   -- ISO 8601 UTC
    revogado INTEGER NOT NULL DEFAULT 0,  -- 0=Ativo, 1=Revogado
    criado_por_usuario_id INTEGER NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE SET NULL,
    FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_convites_email_status ON convites_usuario(email, revogado, usado_em);
```

#### 2.2. Nova Tabela de Metadados: `configuracoes_sistema`

```sql
CREATE TABLE IF NOT EXISTS configuracoes_sistema (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);
```

*Dicionário de Chaves Homologadas:*
* `initial_admin_seeded`: Registra `'1'` assim que o convite do Day-0 é disparado, prevenindo reexecuções em restarts de container.
* `solides_migracao_status`: Registra `'PENDENTE'`, `'CONCLUIDA'` ou `'PARCIAL'` para sinalizar o status de transição de sistemas na interface.
* `solides_migracao_timestamp`: ISO 8601 UTC do término da última carga em lote do Solides Ponto.

#### 2.3. Nova Tabela de Controle de Lotes Assíncronos: `lotes_convite`

```sql
CREATE TABLE IF NOT EXISTS lotes_convite (
    id TEXT PRIMARY KEY,                  -- UUID v4 identificador do lote
    total INTEGER NOT NULL,
    enviados INTEGER NOT NULL DEFAULT 0,
    falhas INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'processando' CHECK(status IN ('processando', 'concluido', 'falha')),
    criado_em TEXT NOT NULL,              -- ISO 8601 UTC
    criado_por INTEGER NOT NULL,
    FOREIGN KEY(criado_por) REFERENCES usuarios(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_lotes_convite_status ON lotes_convite(status, criado_em);
```

#### 2.4. Atualização de Esquema: Tabela `colaboradores`

Para suportar a carga de dados exportados do Solides Ponto antes da ativação do primeiro acesso do colaborador em `usuarios`:
```sql
-- Adição de coluna de e-mail corporativo em colaboradores
ALTER TABLE colaboradores ADD COLUMN email TEXT NULL;
CREATE INDEX IF NOT EXISTS idx_colaboradores_email ON colaboradores(email);
```

---

### 3. Motor de Migração Cadastral do Solides Ponto

O módulo `backend/domains/migracao.py` atua como motor ETL desacoplado via `MigracaoRepositoryPort`:

```mermaid
sequenceDiagram
    autonumber
    actor Admin as Administrador do RH
    participant UI as Painel Kairós (Frontend)
    participant API as Roteador /api/admin/migracao/solides
    participant ETL as Motor de Migração (Domain)
    participant Repo as MigracaoRepositoryPort
    participant DB as Banco de Dados (pontos.db / PostgreSQL)

    Admin->>UI: Upload de CSV ou XLSX exportado do Solides
    UI->>API: POST /api/admin/migracao/solides (multipart/form-data)
    API->>ETL: processar_arquivo_solides(file_bytes, nome_arquivo)
    ETL->>ETL: Detecção de Encoding (utf-8-sig, utf-8, cp1252) ou XLSX (openpyxl)
    ETL->>ETL: Normalização de Cabeçalhos via Dicionário de Sinônimos
    ETL->>ETL: Higienização de CPFs (Módulo 11) e normalização de e-mails
    ETL->>Repo: upsert_empresa(empresa_data)
    ETL->>Repo: upsert_jornada(jornada_data)
    ETL->>Repo: upsert_colaboradores_em_lote(colaboradores_validos)
    Repo->>DB: Executa batch insert/update atômico
    ETL-->>API: Resultado: { total, importados, inconsistencias }
    API-->>UI: Exibe Modal com Resumo e Lista de Linhas com Alerta
    Admin->>UI: Clica em "Disparar Convites em Massa"
    UI->>API: POST /api/auth/invites/bulk
    API-->>UI: 202 Accepted { batch_id, total }
    Note over API,Repo: Despacho assíncrono em background (25/s)
    loop Polling de Progresso
        UI->>API: GET /api/auth/invites/bulk/{batch_id}
        API-->>UI: 200 OK { total, enviados, falhas, status }
    end
```

---

### 4. Ciclo de Vida do Day-0 e Descomissionamento da Conta de Setup

O ciclo de vida operacional da conta de setup adota uma máquina de estados com transição determinística:

```mermaid
stateDiagram-v2
    [*] --> ZERO_STATE: Banco vazio (0 usuários)
    ZERO_STATE --> BOOTSTRAP: Startup com INITIAL_ADMIN_EMAIL (Dev)
    BOOTSTRAP --> DEV_ACTIVE: Dev ativa conta via /onboarding
    DEV_ACTIVE --> DEV_ACTIVE: Dev executa migração Solides Ponto
    DEV_ACTIVE --> DEV_ACTIVE: Dev convida Admin RH 1 e Admin RH 2
    DEV_ACTIVE --> FULLY_GOVERNED: Admins de RH ativam (Admins >= 2)
    FULLY_GOVERNED --> DECOMMISSIONED: Dev inativa ou ajusta sua conta (restando >= 2 admins)
```

1. **Idempotência no Lifespan:**
   * O sistema inspeciona:
     ```python
     initial_email = os.getenv("INITIAL_ADMIN_EMAIL", "").strip()
     if initial_email and repo.contar_usuarios_ativos() == 0 and repo.contar_convites_por_email(initial_email) == 0:
         # Cria registro em convites_usuario (role='admin', colaborador_id=NULL)
         # O registro em usuarios SÓ É CRIADO quando o convite for completado em /api/auth/invites/complete
         ...
     elif not initial_email and repo.contar_usuarios_ativos() == 0:
         logger.warning("[KAIRÓS DAY-0 WARNING] Base sem usuários ativos e INITIAL_ADMIN_EMAIL não configurado. Provisionamento aguarda configuração de ambiente.")
     ```
2. **Descomissionamento Seguro:** Quando os dois administradores do RH ativarem suas contas ($N = 3$), a conta do desenvolvedor é desativada com segurança (`ativo = 0`) via rota administrativa, sem criar vínculos contratuais fictícios na folha de pagamento ou poluir o PTRP sob a Portaria 671.

---

### 5. Invariante Matemática de Governança Multi-Admin com Proteção Anti-TOCTOU

A proteção é executada com bloqueio transacional pessimista agnóstico ao dialeto relacional, garantindo equivalência entre desenvolvimento/testes (`pontos.db` SQLite) e produção (PostgreSQL):
* **Sob SQLite (`pontos.db` / Testes):** O método `bloquear_administradores_para_atualizacao()` dispara `c.execute("BEGIN IMMEDIATE")` na transação do repositório, garantindo exclusividade de escrita e prevenindo concorrência antes da leitura do quórum.
* **Sob PostgreSQL:** A tradução do cursor ou a chamada direta executa `SELECT pg_advisory_xact_lock(2001)` ou `SELECT id FROM usuarios WHERE role = 'admin' AND ativo = 1 FOR UPDATE`, serializando operações concorrentes sem lançar exceções de sintaxe.

```python
def validar_restricao_multi_admin(
    user_id_alvo: int,
    repo: IdentidadeRepositoryPort,
    nova_role: Optional[str] = None,
    inativando: bool = False
) -> None:
    # 1. Adquire bloqueio transacional pessimista agnóstico ao dialeto mantendo a conexão aberta
    #    Em SQLite: repo.iniciar_transacao_admin() dispara BEGIN IMMEDIATE
    #    Em PostgreSQL: dispara SELECT pg_advisory_xact_lock(2001) ou lock de linha
    repo.iniciar_transacao_admin()
    try:
        usuario_alvo = repo.buscar_usuario_por_id(user_id_alvo)
        # Se o usuário não existe, não é admin ou já está inativo, a operação não altera o quórum de administradores ativos
        if not usuario_alvo or usuario_alvo["role"] != "admin" or not usuario_alvo.get("ativo", 1):
            return

        # Se a operação for rebaixar o cargo ou inativar/deletar um admin
        if inativando or (nova_role and nova_role != "admin"):
            total_admins_ativos = repo.contar_admins_ativos()
            # Se a projeção pós-operação deixar menos de 2 administradores ativos
            if (total_admins_ativos - 1) < 2:
                raise MultiAdminViolationError(
                    "Operação bloqueada pela Governança Multi-Admin: O sistema exige no mínimo "
                    "2 administradores corporativos ativos. Ative um novo administrador antes de "
                    "remover ou alterar a função deste usuário."
                )
    except Exception:
        repo.desfazer_transacao()
        raise
    # A persistência subsequente (atualizar_role_usuario ou inativar_usuario)
    # é executada na mesma conexão transacional, seguida de repo.confirmar_transacao() e repo.fechar().
```

---

### 6. Especificação dos Contratos de API (Endpoints REST)

| Método | Endpoint | Autenticação / RBAC | Payload / Query | Resposta de Sucesso | Erros Esperados (Status & Exceção) | Descrição |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/auth/invites/validate` | Pública | `?token={raw_token}` | `200 OK` + dados cadastrais | `400` (Token ausente/inválido)<br>`410` (Token expirado `{"detail": {"mensagem": "...", "email": "..."}}`) | Valida vigência do token e exibe dados para formulário |
| `POST` | `/api/auth/invites/complete` | Pública | `{ token, senha, confirmacao_senha, termo_lgpd_versao }` | `200 OK` `{ access_token, token_type: "bearer", user }` + Cookie `refresh_token` | `400` (Senha fraca / divergente)<br>`410` (Token expirado)<br>`429` (Rate limit excedido) | Registra senha, grava termo LGPD e conclui onboarding com auto-login |
| `POST` | `/api/auth/invites/resend-self` | Pública (Rate Limited) | `{ email }` | `200 OK` (*blind response*) | `429` (Cooldown 15m / Rate limit IP) | Auto-serviço com cooldown de 15m para links expirados |
| `POST` | `/api/auth/invites` | Exige `admin` | `{ email, role, colaborador_id }` | `201 Created` + resumo do convite | `400` (Perfil inválido)<br>`409` (E-mail já ativo) | Emite novo convite individual |
| `POST` | `/api/auth/invites/{id}/resend` | Exige `admin` | N/A | `200 OK` + novo prazo renovado | `404` (Convite não encontrado) | Revoga anteriores e reenvia novo link |
| `GET` | `/api/auth/invites` | Exige `admin` | `?status=...&page=...` | `200 OK` + lista paginada | `400` (Filtro inválido) | Tabela de gestão de convites com badges |
| `POST` | `/api/auth/invites/bulk` | Exige `admin` | `{ colaborador_ids: [...] }` | `202 Accepted` `{ batch_id, total }` | `400` (Lista vazia / inválida) | Enfileira emissão em lote com throttling (25/s) |
| `GET` | `/api/auth/invites/bulk/{batch_id}` | Exige `admin` | N/A | `200 OK` `{ total, enviados, falhas, status }` | `404` (Lote não encontrado) | Consulta progresso em tempo real do lote de convites |
| `POST` | `/api/admin/migracao/solides` | Exige `admin` | Multipart CSV / XLSX | `200 OK` + relatório de carga | `422` (Formato inválido / colunas ausentes) | Importação resiliente de cadastro do Solides Ponto |
| `PATCH` | `/api/auth/users/{id}/role` | Exige `admin` | `{ "nova_role": "gestor" }` | `200 OK` + status atualizado | `403` (`MultiAdminViolationError`)<br>`404` (Usuário não encontrado) | Altera role (aplica trava anti-TOCTOU `(admins - 1) < 2`) |
| `DELETE` | `/api/auth/users/{id}` | Exige `admin` | N/A | `200 OK` + confirmação | `403` (`MultiAdminViolationError`)<br>`404` (Usuário não encontrado) | Inativa usuário (aplica trava anti-TOCTOU `(admins - 1) < 2`) |

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative 1: Conta Mestre Fixa de Desenvolvedor Não-Nominal (`dev` / `suporte`)
* **Pros:** Simplicidade de implementação imediata; acesso garantido para a equipe técnica sem fluxos adicionais.
* **Cons:** Violação frontal do princípio de não-repúdio da Portaria MTP 671/2021 e da rastreabilidade da LGPD. Uma conta genérica impede a auditoria fiscal sobre quem realizou tratamentos no PTRP e cria uma credencial estática de alto privilégio.
* **Reason for Rejection:** *Rejected by author:* Substituída pela conta nominal transicional de setup com descomissionamento seguro assim que os 2 admins de RH assumem.

### Alternative 2: First-Run Setup Wizard Aberto na Web (`/setup`)
* **Pros:** Experiência de instalação intuitiva para usuários leigos sem necessidade de variáveis de ambiente.
* **Cons:** Risco severo de condição de corrida (*race condition*). Se a URL for exposta na rede ou internet antes do primeiro acesso do RH, qualquer terceiro pode acessar e se cadastrar como Administrador Titular, sequestrando a instância.
* **Reason for Rejection:** *Rejected by author:* Inseguro para ambientes em nuvem ou redes corporativas abertas sem controle de perímetro no Day-0.

### Alternative 3: CLI de Inicialização Exclusiva no Terminal
* **Pros:** Alta segurança e controle técnico sobre quem executa a inicialização no servidor.
* **Cons:** Perpetua a dependência operacional ("bus factor = 1"). O RH não opera terminais SSH ou linhas de comando, tornando o desenvolvedor indispensável a cada novo deploy.
* **Reason for Rejection:** *Rejected by author:* A CLI foi descartada como mecanismo primário, mas mantida como utilitário de emergência (*break-glass*).

### Alternative 4: Reenvio de Convites Permitido para Gestores
* **Pros:** Descentralização operacional, permitindo que líderes de equipe resolvam pendências de seus liderados.
* **Cons:** Risco de escalonamento indevido de privilégios e emissão de links para contas fora do departamento do gestor.
* **Reason for Rejection:** *Rejected by author:* Gestores possuem alçada apenas sobre a jornada operacional; a gestão de identidades é prerrogativa exclusiva de administradores. O atrito foi mitigado pelo auto-serviço de reenvio pelo próprio colaborador.

### Alternative 5: Recadastro Manual sem Módulo de Migração
* **Pros:** Nenhuma necessidade de implementar o motor ETL e parsers de planilhas.
* **Cons:** Centenas de horas de trabalho manual para o RH, risco elevado de erros de digitação em CPFs, PIS e jornadas contratuais, inviabilizando a virada do sistema a partir do Solides Ponto.
* **Reason for Rejection:** *Rejected by author:* A migração fluida do Solides Ponto é condição mandatória para adoção do software pela empresa.

--------------------------------------------------------------------------------

## Non-Functional Requirements

### 1. Segurança e Criptografia
* **Hashing de Senha:** PBKDF2-HMAC-SHA256 com 100.000 iterações e salt aleatório de 16 bytes.
* **Proteção contra Enumeração e Timing Attacks:** A validação de tokens utiliza tempo constante (`secrets.compare_digest`). O endpoint `/api/auth/invites/resend-self` adota *blind response* uniforme (HTTP 200) e o login contra e-mails inexistentes executa hash sintético (`dummy_hash`).
* **Taxa de Requisições (Rate Limiting) e Cooldown:** As rotas públicas de convite são protegidas por `RateLimiter` em memória (máximo de 5 tentativas consecutivas por IP). A renovação de tokens pelo mesmo e-mail exige cooldown obrigatório de 15 minutos entre solicitações.

### 2. Desempenho e Concorrência
* **Processamento de Carga em Lote:** O parser de CSV/XLSX do Solides processa até 5.000 registros em menos de 1,5 segundos utilizando batch inserts e transações com isolamento de erros por linha.
* **Despacho Assíncrono com Throttling:** Envio de e-mails em lote desacoplado da requisição HTTP via `BackgroundTasks` com espaçamento de segurança fixado em no máximo 25 e-mails por segundo para evitar penalizações de spam em provedores corporativos (Google Workspace / Microsoft 365).

### 3. Auditoria e Rastreabilidade LGPD
* Toda emissão, reenvio, expiração, conclusão de convite e ativação via break-glass grava evento imutável na tabela `auditoria_lgpd` contendo o ID do usuário responsável (ou `SYSTEM_BOOTSTRAP`), endereço IP, timestamp UTC e metadados da operação.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

Esta seção enumera categoricamente todos os arquivos que serão criados ou modificados, fornecendo a justificativa arquitetural e o escopo exato de mudanças para viabilizar a implementação direta e sem ambiguidades.

### Target Files to Create/Modify

#### 1. `requirements.txt` (Modify)
* **Type / Scope:** Dependências de Terceiros do Backend.
* **Proposed Changes:**
  * Adicionar `openpyxl>=3.1.2` para suporte a parsing e decodificação nativa de arquivos Excel `.xlsx` na migração do Solides Ponto.
  * Adicionar `python-multipart>=0.0.9` para processamento seguro de uploads multipart/form-data no endpoint de migração.

#### 2. `backend/database.py` (Modify)
* **Type / Scope:** Schemas SQL e Persistência Relacional (SQLite & PostgreSQL).
* **Proposed Changes:**
  * Declarar e executar a criação da tabela `convites_usuario` com os campos `id`, `token_hash`, `email`, `role`, `colaborador_id`, `expira_em`, `criado_em`, `usado_em`, `revogado` e `criado_por_usuario_id`.
  * Declarar e executar a criação da tabela `configuracoes_sistema` (`chave`, `valor`, `atualizado_em`).
  * Declarar e executar a criação da tabela `lotes_convite` (`id`, `total`, `enviados`, `falhas`, `status`, `criado_em`, `criado_por`).
  * Executar migração idempotente de schema adicionando a coluna `email TEXT NULL` na tabela `colaboradores` e índice `idx_colaboradores_email`.
  * Criar índices `idx_convites_email_status` e `idx_lotes_convite_status`.
  * Condicionar os inserts de seeds de usuários estáticos (`admin123`, `gestor123`, `colab123`) estritamente a `os.getenv("ENVIRONMENT", "development").lower() in ("development", "test")`, bloqueando sua inserção caso `ENVIRONMENT == "production"`.

#### 3. `backend/core/ports.py` (Modify)
* **Type / Scope:** Interfaces e Portas Hexagonais (DIP / Clean Architecture - [ADR-003](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/docs/adr/ADR-003-clean-architecture-dip-ports.md)).
* **Proposed Changes:**
  * Expandir `IdentidadeRepositoryPort`:
    * `criar_convite(self, convite_data: dict) -> int`
    * `buscar_convite_por_hash(self, token_hash: str) -> Optional[dict]`
    * `buscar_ultimo_convite_por_email(self, email: str) -> Optional[dict]`
    * `revogar_convites_por_email(self, email: str) -> int`
    * `marcar_convite_usado(self, convite_id: int) -> None`
    * `listar_convites(self, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[dict]`
    * `contar_usuarios_ativos(self) -> int`
    * `contar_admins_ativos(self) -> int`
    * `iniciar_transacao_admin(self) -> None` (Dispara `BEGIN IMMEDIATE` no SQLite ou `SELECT pg_advisory_xact_lock(2001)` no PostgreSQL mantendo conexão ativa)
    * `confirmar_transacao(self) -> None`
    * `desfazer_transacao(self) -> None`
    * `fechar(self) -> None`
    * `contar_convites_por_email(self, email: str) -> int`
    * `atualizar_role_usuario(self, user_id: int, nova_role: str) -> None`
    * `inativar_usuario(self, user_id: int) -> None`
    * `obter_configuracao(self, chave: str) -> Optional[str]`
    * `salvar_configuracao(self, chave: str, valor: str) -> None`
    * `salvar_lote_convite(self, lote_data: dict) -> None`
    * `atualizar_progresso_lote_convite(self, lote_id: str, enviados: int, falhas: int, status: str) -> None`
    * `buscar_lote_convite(self, lote_id: str) -> Optional[dict]`
    * Utilização canônica de `registrar_auditoria_lgpd(self, usuario_id, acao, tipo_recurso, recurso_id, detalhes, ip_origem)` existente no repositório.
  * Declarar `MigracaoRepositoryPort`:
    * `upsert_empresa(self, empresa_data: dict) -> int`
    * `upsert_jornada(self, jornada_data: dict) -> int`
    * `upsert_colaboradores_em_lote(self, colaboradores: List[dict]) -> dict`
    * `buscar_colaborador_por_cpf(self, cpf: str) -> Optional[dict]`
  * Definir o protocolo `EmailSenderPort`:
    * `enviar_email_convite(self, destinatario: str, nome: str, link_onboarding: str, expira_em_horas: int) -> bool`

#### 4. `backend/core/exceptions.py` (Modify)
* **Type / Scope:** Hierarquia de Exceções de Domínio.
* **Proposed Changes:**
  * Criar `ConviteInvalidoError(DomainError)` (HTTP 400).
  * Criar `ConviteExpiradoError(DomainError)` (HTTP 410 Gone) inicializado com `self.detail = {"mensagem": "Convite expirado.", "email": email}`.
  * Criar `MultiAdminViolationError(DomainError)` (HTTP 403 Forbidden).
  * Criar `MigracaoFormatoInvalidoError(DomainError)` (HTTP 422 Unprocessable Entity).

#### 5. `backend/domains/identidade.py` (Modify)
* **Type / Scope:** Casos de Uso Puros do Domínio de Identidade e RBAC (100% Desacoplados de Frameworks Web).
* **Proposed Changes:**
  * `solicitar_criacao_convite(req, admin_user, repo, email_sender, client_ip)`: Valida e-mail; gera token `secrets.token_urlsafe(32)`; SHA-256; TTL diferenciado (24h admin, 48h gestor, 7 dias colaborador); despacha via `email_sender` e grava em `auditoria_lgpd`.
  * `validar_token_convite(raw_token, repo)`: Calcula SHA-256; busca convite; valida se não está revogado, se `usado_em` é nulo e se `expira_em > NOW()`; retorna dados cadastrais do colaborador associado. Se expirado, lança `ConviteExpiradoError(email=convite["email"])`.
  * `concluir_onboarding_convite(req, repo, client_ip)`: Valida token; valida força da senha; gera hash PBKDF2; ativa usuário; grava consentimento em `auditoria_lgpd`; marca convite como usado; retorna `{ "access_token": token, "token_type": "bearer", "user": user_dict }`.
  * `autosservico_reenvio_convite(email, repo, email_sender, client_ip)`: Aplica rate limit e cooldown de 15 minutos; invalida tokens anteriores e reenvia link com TTL respectivo; retorna blind response uniforme.
  * `reenviar_convite(convite_id, admin_user, repo, email_sender, client_ip)`: Busca convite; revoga anteriores (`revogado = 1`); gera novo token de 32 bytes; reenvia e-mail.
  * `validar_restricao_multi_admin(user_id_alvo, repo, nova_role, inativando)`: Aplica a trava matemática anti-TOCTOU `(total_admins - 1) < 2` sob o ciclo transacional `iniciar_transacao_admin()` / `confirmar_transacao()` / `desfazer_transacao()`.
  * `criar_lote_convites(colaborador_ids, admin_user_id, repo)`: Criação da entidade persistida em `lotes_convite` com geração de `batch_id` UUIDv4, retornando metadados do lote e lista de tarefas de despacho (recuperando os e-mails de `colaboradores.email`).
  * `processar_envio_lote_convites(lote_id, tarefas_envio, repo, email_sender)`: Executa despacho assíncrono com throttling (25/s), gerenciando conexões de ciclo curto e atualizando periodicamente o progresso em `lotes_convite` a cada lote.

#### 6. `backend/domains/migracao.py` (Create)
* **Type / Scope:** Motor de Extração, Validação e Carga (ETL) Resiliente do Solides Ponto.
* **Proposed Changes:**
  * `processar_arquivo_solides(file_bytes, nome_arquivo, migracao_repo, identidade_repo, admin_user_id, client_ip)`:
    * Detecção automática de encodings (`utf-8-sig`, `utf-8`, `cp1252`, `iso-8859-1`) para CSV e decodificação via `openpyxl` para XLSX.
    * Mapeamento de colunas com dicionário flexível de sinônimos.
    * Sanitização e validação de CPFs usando algoritmo de Módulo 11 da Receita Federal.
    * Validação de formato de PIS e higienização de e-mails corporativos.
    * Execução atômica via `migracao_repo.upsert_colaboradores_em_lote()`, persistindo o e-mail em `colaboradores.email`; linhas inconsistentes retornadas em lista estruturada `{ linha, motivo }`.
    * Gravação de metadados em `configuracoes_sistema` e log de auditoria em `auditoria_lgpd`.

#### 7. `backend/adapters/email_sender.py` (Create)
* **Type / Scope:** Adaptadores Concretos de Saída (Infraestrutura).
* **Proposed Changes:**
  * `ConsoleEmailSenderAdapter`: Implementação padrão de desenvolvimento. Formata banner no stdout contendo destinatário, data de expiração e URL completa de ativação.
  * `SMTPEmailSenderAdapter`: Implementação de produção via `smtplib` e `email.mime`, com STARTTLS, throttling de vazão (25 envios/segundo) e variáveis de ambiente (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`).

#### 8. `backend/repositories/sql_repositories.py` (Modify)
* **Type / Scope:** Adaptador de Repositório SQL Concreto Centralizado.
* **Proposed Changes:**
  * Estender `SqlIdentidadeRepository`:
    * Implementar gestão de conexão ativa (`self._conn`) para o ciclo de transação administrativa (`iniciar_transacao_admin`, `confirmar_transacao`, `desfazer_transacao`, `fechar`).
    * Implementar queries parametrizadas para as operações de `convites_usuario`, `configuracoes_sistema`, `lotes_convite`, `contar_usuarios_ativos`, `contar_admins_ativos`, `atualizar_role_usuario`, `inativar_usuario` e `registrar_auditoria_lgpd`.
  * Adicionar `SqlMigracaoRepository` implementando `upsert_empresa`, `upsert_jornada` e `upsert_colaboradores_em_lote` (com persistência em `colaboradores.email`) com controle transacional atômico no banco de dados.

#### 9. `backend/routers/auth_lgpd.py` (Modify)
* **Type / Scope:** Controladores de API REST FastAPI.
* **Proposed Changes:**
  * `GET /api/auth/invites/validate`: Endpoint público com rate limit para conferência de token no carregamento da tela de onboarding (repassando `detail` com mensagem e e-mail em HTTP 410).
  * `POST /api/auth/invites/complete`: Endpoint público para submissão de senha e termo LGPD, emitindo tokens de sessão, configurando cookie `refresh_token` e retornando payload de auto-login.
  * `POST /api/auth/invites/resend-self`: Endpoint público blind response para auto-serviço de reenvio com cooldown de 15 minutos.
  * `POST /api/auth/invites`: Endpoint protegido por `require_role(["admin"])` para emissão individual.
  * `POST /api/auth/invites/{id}/resend`: Endpoint protegido por `require_role(["admin"])` para reenvio administrativo.
  * `GET /api/auth/invites`: Endpoint protegido por `require_role(["admin"])` para listagem paginada e filtros de status.
  * `POST /api/auth/invites/bulk`: Endpoint assíncrono protegido por `require_role(["admin"])` que injeta `background_tasks: BackgroundTasks`, invoca `criar_lote_convites`, agenda `background_tasks.add_task(processar_envio_lote_convites, ...)` e retorna `202 Accepted` com `batch_id`.
  * `GET /api/auth/invites/bulk/{batch_id}`: Endpoint protegido por `require_role(["admin"])` que consulta o progresso persistido em `lotes_convite`.
  * `PATCH /api/auth/users/{id}/role`: Endpoint protegido por `require_role(["admin"])` para alteração de cargo.
  * `DELETE /api/auth/users/{id}`: Endpoint protegido por `require_role(["admin"])` para inativação de conta.

#### 10. `backend/routers/dependencies.py` (Modify)
* **Type / Scope:** Centralização de Injeção de Dependências FastAPI (ADR-003).
* **Proposed Changes:**
  * Declarar provedor `get_migracao_repo() -> MigracaoRepositoryPort` instanciando `SqlMigracaoRepository`.
  * Declarar provedor `get_email_sender() -> EmailSenderPort`, retornando `SMTPEmailSenderAdapter` em produção ou `ConsoleEmailSenderAdapter` em desenvolvimento/testes.

#### 11. `backend/routers/migracao.py` (Create)
* **Type / Scope:** Controlador REST de Migração.
* **Proposed Changes:**
  * `POST /api/admin/migracao/solides`: Endpoint multipart/form-data restrito a administradores para upload de CSV/XLSX e retorno do relatório de migração com linhas inconsistentes.

#### 12. `backend/main.py` (Modify)
* **Type / Scope:** Configuração da Aplicação FastAPI e Eventos de Ciclo de Vida.
* **Proposed Changes:**
  * Registrar o roteador `migracao.router`.
  * Na função `@asynccontextmanager async def lifespan(app: FastAPI)`:
    * Executar `init_db()`.
    * Checagem idempotente: se `initial_email` configurado, `repo.contar_usuarios_ativos() == 0` e `repo.contar_convites_por_email(initial_email) == 0`:
      * Executar criação de convite em `convites_usuario` para a conta de setup nominal.
      * Salvar chave `initial_admin_seeded = "1"` em `configuracoes_sistema`.
      * Despachar e-mail e emitir log no console com a URL de ativação.
    * Fallback warning: Se `contar_usuarios_ativos() == 0` e `initial_email` ausente, emitir log de alerta estruturado.

#### 13. `tools/break_glass_admin.py` (Create)
* **Type / Scope:** Utilitário de Recuperação de Emergência (Infraestrutura/CLI).
* **Proposed Changes:**
  * Script CLI executável exclusivamente no terminal do servidor com privilégios locais para injetar ou redefinir credenciais de um administrador corporativo caso ambos percam acesso simultaneamente, gravando registro compulsório em `auditoria_lgpd`.

#### 14. `reset_ambiente.py` (Modify)
* **Type / Scope:** Script de Higienização de Ambiente e Banco de Testes.
* **Proposed Changes:**
  * Incluir as tabelas `convites_usuario`, `configuracoes_sistema` e `lotes_convite` tanto no array `tabelas_transacionais` quanto no array `todas_tabelas` para truncamento e telemetria limpa em cada reset.

#### 15. `frontend/src/core/auth/rbac.ts` (Modify)
* **Type / Scope:** Definição Canônica de RBAC e Proteção de Rotas SPA.
* **Proposed Changes:**
  * Adicionar mapeamento em `ROUTE_ROLES`:
    * `'/admin/convites': ['admin']`
    * `'/admin/migracao': ['admin']`

#### 16. `frontend/src/layouts/Header.tsx` (Modify)
* **Type / Scope:** Barra de Navegação Superior e Menu do Administrador.
* **Proposed Changes:**
  * Adicionar itens de navegação condicionados ao perfil `admin`:
    * "Convites & Acessos" direcionando para `/admin/convites`.
    * "Migração Solides" direcionando para `/admin/migracao`.

#### 17. `frontend/src/features/auth/pages/OnboardingPage.tsx` (Create)
* **Type / Scope:** Página SPA React de Ativação do Primeiro Acesso.
* **Proposed Changes:**
  * Rota `/onboarding?token=...`.
  * Chamada `GET /api/auth/invites/validate` usando TanStack Query.
  * Layout Kairós: Cartão centralizado `rounded-2xl`, tipografia `Syne` no título e `Plus Jakarta Sans` nos campos.
  * Exibição em modo somente leitura dos dados: Nome, E-mail Corporativo, Empresa e Matrícula.
  * Inputs de Nova Senha e Confirmação de Senha com medidor visual de entropia e checklist de segurança em tempo real.
  * Caixa de visualização do Termo de Consentimento LGPD com checkbox mandatório.
  * Botão de auto-serviço "Solicitar novo link para meu e-mail" quando o token retornado for `HTTP 410 (Expirado)`, consumindo `error.response?.data?.detail?.email`.
  * Submissão via mutação `POST /api/auth/invites/complete` e redirecionamento com login automático (consumindo tokens retornados).

#### 18. `frontend/src/features/admin/pages/UserInviteManagement.tsx` (Create)
* **Type / Scope:** Interface de Gestão de Convites e Governança Multi-Admin.
* **Proposed Changes:**
  * Rota `/admin/convites`.
  * Tabela com paginação: Destinatário, Cargo/Perfil, Data de Emissão, Expiração (com indicador dinâmico de horas restantes), Status (`PENDENTE`, `EXPIRADO`, `CONCLUÍDO`, `REVOGADO`).
  * Botão de "Reenviar Convite" (visível apenas para admins).
  * Diálogo de Descomissionamento / Inativação com verificação prévia do limiar de 2 administradores.
  * Banner de Governança:
    * Quando em `BOOTSTRAP`: Card de aviso alertando sobre a necessidade de convidar o 2º administrador.
    * Quando em `FULLY_GOVERNED`: Ícone de cadeado e tooltip de bloqueio nos botões de exclusão caso haja apenas 2 admins ativos.

#### 19. `frontend/src/features/admin/components/SolidesMigrationModal.tsx` (Create)
* **Type / Scope:** Componente Modal de Importação Cadastral.
* **Proposed Changes:**
  * Interface drag-and-drop para arquivos `.csv` e `.xlsx`.
  * Resumo prévio pós-upload: Total de linhas, colaboradores válidos identificados e alertas de inconsistência.
  * Ação de execução com opção de checkbox: "Disparar convites de ativação por e-mail automaticamente após a carga".
  * Barra de progresso conectada ao polling de `GET /api/auth/invites/bulk/{batch_id}`.

#### 20. `frontend/src/App.tsx` (Modify)
* **Type / Scope:** Roteamento Principal da Aplicação React.
* **Proposed Changes:**
  * Declarar rota pública `/onboarding` desacoplada do layout autenticado.
  * Declarar rotas administrativas `/admin/convites` e `/admin/migracao` integradas ao painel de administração.

#### 21. `tests/test_convites_domain.py` (Create)
* **Type / Scope:** Testes Unitários de Domínio (pytest).
* **Proposed Changes:**
  * Teste de cálculo e validação do TTL diferenciado (24h para admin, 48h para gestor, 7 dias para colaborador).
  * Teste de revogação em cascata de tokens anteriores ao reenviar.
  * Teste do auto-serviço de reenvio de convite expirado com blind response e cooldown de 15m.
  * Teste de bloqueio de violação de governança Multi-Admin (proibição de remoção com 2 admins sob bloqueio pessimista).
  * Teste de descomissionamento seguro com 3 admins ativos e proteção sobre admins já inativos.
  * Teste de validação de entropia e complexidade de senhas.

#### 22. `tests/test_solides_migracao.py` (Create)
* **Type / Scope:** Testes Unitários de Migração ETL (pytest).
* **Proposed Changes:**
  * Teste de detecção automática de encodings (`utf-8-sig`, `cp1252`) e suporte a XLSX (`openpyxl`).
  * Teste de normalização de sinônimos de colunas do Solides Ponto.
  * Teste de sanitização de CPFs (rejeição de CPFs inválidos ou incompletos com isolamento em relatório).
  * Teste de persistência de e-mail corporativo em `colaboradores.email`.
  * Teste de mapeamento de escalas e dados contratuais.

#### 23. `tests/test_onboarding_lifecycle.py` (Create)
* **Type / Scope:** Testes de Integração de API (pytest / TestClient).
* **Proposed Changes:**
  * Teste de idempotência do bootstrapping Day-0 no startup do FastAPI (sem criação prematura em `usuarios`).
  * Teste do ciclo completo de ativação com gravação imutável em `auditoria_lgpd` e retorno de tokens de sessão.
  * Teste do ciclo de vida: Dev ativa $\rightarrow$ importa base Solides $\rightarrow$ convida 2 admins de RH $\rightarrow$ ambos ativam $\rightarrow$ Dev desativa conta com sucesso.
  * Teste de concorrência anti-TOCTOU com simulação de 2 demotes simultâneos bloqueando ambos em quórum mínimo.
  * Teste de emissão assíncrona em lote (`POST /api/auth/invites/bulk` $\rightarrow$ `202 Accepted` e polling).
  * Teste do script utilitário break-glass em modo de emergência.

---

### Verification Plan

#### 1. Execução de Testes Automatizados
```bash
pytest tests/test_convites_domain.py tests/test_solides_migracao.py tests/test_onboarding_lifecycle.py -v
```
*Critério de Sucesso:* 100% dos testes unitários e de integração executados com status `PASSED` e cobertura sobre todas as ramificações de erro (tokens expirados, duplicidade e governança anti-TOCTOU).

#### 2. Validação da Higienização da Base de Dados
```bash
python reset_ambiente.py
```
*Critério de Sucesso:* A execução de `reset_ambiente.py` deve restaurar o banco `pontos.db` para o estado de schema homologado, exibindo a contagem zerada para `convites_usuario`, `configuracoes_sistema` e `lotes_convite`.

#### 3. Validação do Build do Frontend
```bash
cd frontend && npm run build
```
*Critério de Sucesso:* Compilação limpa sem erros de tipagem TypeScript ou quebras de CSS Tailwind.

#### 4. Validação de Governança Git & GitHub Issues (AGENTS.md §3)
```bash
python tools/gh_issues.py list
```
*Critério de Sucesso:* Cada entrega vinculada a uma Issue no GitHub, commits seguindo a regra `closes #XX` e validação pelo hook `.githooks/commit-msg`.

--------------------------------------------------------------------------------

*Drafted with EGM*
