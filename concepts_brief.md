# Kairós: Especificação Técnica e Funcional da Expansão (Rotinas Diárias & Jornada do DP)

* **Autor:** Victor Lacerda (@Varto-Kai)
* **Data:** 2026-11-13
* **Versão:** 1.3.0
* **Status:** Especificação Auditada, Aprovada e Pronta para Implementação (Stage 9 Concluído)

---

## 1. Visão Geral & Decisões Fundamentais

Especificação técnica, regras de negócio e interfaces para a expansão do sistema Kairós.

### 1.1. Invariantes de Arquitetura e Preservação de Módulos
1. **Preservação dos Módulos Existentes:** O coletor de ponto (`REP-P`), o espelho de ponto e relatórios fiscais (`/espelho`), o motor de apuração (`CalculationEngine`) e a infraestrutura de escalas permanecem inalterados.
2. **Reaproveitamento de Componentes:**
   - A assinatura do trabalhador com hash SHA-256 é mantida conforme implementada no banco (`espelho_mensal`) e na API (`POST /api/espelho/assinar`). A expansão adiciona a contra-assinatura do gestor/empresa com hash correspondente, painel gerencial de adesão e contestação formal.
   - O módulo de Atestados e Afastamentos utiliza o agregado de tratamento do PTRP (`ajustes`), vinculando metadados médicos na tabela satélite `detalhes_atestado`.
3. **Event Sourcing & CQRS no Core Transacional (ADR-006):**
   - Alterações de estado no core emitem eventos imutáveis em stream dedicada (`stream_id = f"{aggregate_type}-{id}"`) na tabela `event_store` com controle de concorrência otimista (`version`).
   - Tabelas relacionais operam como Projeções de Leitura CQRS síncronas.
4. **Exclusões de Escopo:**
   - A rota legada `/admin/migracao` e a ingestão de planilhas da Solides são descontinuadas e removidas por completo do sistema.
   - A funcionalidade "Central do Contador" está fora de escopo.
   - A "Apropriação de Horas" está coberta pelas rotinas de coleta de ponto e espelho.

### 1.2. Requisito Mandatório de Coleta Livre (Portaria MTP 671/2021)
O coletor REP-P jamais bloqueia ou recusa marcações de ponto, inclusive durante afastamentos ou férias. Toda marcação válida é gravada com HTTP 200, NSR sequencial e hash SHA-256. Caso ocorra uma marcação durante período de ausência homologada, o cálculo sinaliza reativamente a ocorrência passiva `BatidaEmPeriodoDeAfastamento` para conferência do DP.

---

## 2. Mapa de Navegação & Arquitetura de Informação

A barra superior de navegação é adaptativa ao papel do usuário (RBAC) e utiliza tipografia `Manrope` e `Fira Code` sobre a paleta Deep Oceanic Cyan:

### Perfil Colaborador
1. **Bater Ponto (`/`)**: Coletor REP-P com sincronização de horário com servidor (NTP), geolocalização, reconhecimento facial e fila offline.
2. **Meu Espelho (`/espelho`)**:
   - Aba **Apontamentos Diários**: Jornada realizada, horas extras 50%/100%, banco de horas e comprovantes SHA-256.
   - Aba **Atestados & Afastamentos**: Histórico de atestados enviados e formulário de submissão.
   - Aba **Minhas Férias**: Saldo de dias, períodos aquisitivo/concessivo e formulário de solicitação.
   - Aba **Assinar Folha**: Espelhos mensais com visualizador e confirmação de assinatura eletrônica.
3. **Meus Documentos (`/meus-documentos`)**: Visualização de contratos, termos e espelhos assinados custodiados no prontuário.

### Perfis Gestor e Admin
1. **Pendências (`/pendencias`)**: Painel agregador de triagem (BFF) com contadores de itens aguardando aprovação (Ajustes PTRP, Atestados, Inconsistências de batidas, Escalas e Férias).
2. **Colaboradores (`/colaboradores`)**: Gestão cadastral de funcionários, contratos, escalas e concessão opcional de acesso.
3. **Férias (`/ferias`)**: Gestão de prazos concessivos com alerta de dobra (Art. 137 CLT), mapa da equipe e aprovações.
4. **Prontuário Digital GED (`/gestao/documentos`)**: Custódia de anexos de atestados, termos e espelhos assinados com controle de acesso LGPD.
5. **Admissão Digital (`/admissoes`)**: Gestão de processos de pré-cadastro para novos colaboradores.
6. **Escalas & Plantões (`/escalas`)**: Gestão de turnos, folgas quinzenais dominicais (Art. 386 CLT) e escalas 5x2 / 6x1 / 12x36.
7. **Auditoria & Fiscal (`/admin`)**: Fechamento de competências mensais, integridade de cadeia NSR, exportação AFD/AEJ e logs LGPD.

---

## 3. Fase 1: Fundação de Pessoas & Central de Triagem

### 3.1. Módulo Colaboradores
* **Objetivo:** Gestão cadastral de trabalhadores integrando dados contratuais e provisionamento opcional de login.
* **Modelo de Dados (Extensão da tabela `colaboradores`):**
  - Campos adicionados via migração idempotente:
    - `data_admissao DATE NOT NULL DEFAULT CURRENT_DATE`
    - `data_nascimento DATE`
    - `telefone VARCHAR(20)`
    - `status_contratual VARCHAR(20) DEFAULT 'ATIVO'` (`ATIVO`, `AFASTADO`, `FERIAS`, `DESLIGADO`)
    - `data_desligamento DATE NULL`
    - `salario_base DECIMAL(10,2)`
    - `tipo_contrato VARCHAR(20) DEFAULT 'CLT'` (`CLT`, `ESTAGIO`, `PJ`, `APRENDIZ`)
* **Regras de Negócio e Segurança:**
  - O campo `salario_base` é omitido nos schemas Pydantic de saída para perfis `colaborador` e `gestor`, acessível apenas a `admin`.
  - A transição para o status `DESLIGADO` revoga credenciais ativas: executa `UPDATE credenciais_offline SET revogada = 1 WHERE colaborador_id = :id` e incrementa a versão de token do usuário.
* **Endpoints:**
  - `GET /api/colaboradores`: Listagem com filtros por status, departamento e busca textual (migrado de `auth_lgpd.py` preservando compatibilidade para o painel de convites).
  - `POST /api/colaboradores`: Cadastro com provisionamento opcional de convite via `convites_usuario`.
  - `GET /api/colaboradores/{id}`: Detalhamento com escala atual e saldo de férias projetado.
  - `PUT /api/colaboradores/{id}`: Atualização de dados contratuais.
  - `PATCH /api/colaboradores/{id}/status`: Alteração de status e revogação de acessos em caso de desligamento.

---

### 3.2. Módulo Lançar Atestados e Afastamentos
* **Objetivo:** Registro e tratamento legal de ausências justificadas (CLT Art. 473, atestados médicos, licenças e afastamento previdenciário), abonando faltas e preservando o DSR.
* **Arquitetura Event Sourcing & Modelo de Dados:**
  - Cada solicitação de atestado opera como um comando isolado com stream própria: `stream_id = f"atestado-{id}"` (evitando contenção de concorrência com o espelho de ponto).
  - A tabela de custódia de arquivos `documentos_prontuario` tem seu DDL provisionado no Sprint 1 em `backend/database.py` (fundação de GED) para garantir a integridade referencial imediata de `detalhes_atestado.arquivo_id` (resolução BLK-01).
  - Tabela satélite relacional `detalhes_atestado` vinculada por FK a `ajustes.id` e `documentos_prontuario.id`:
    ```sql
    CREATE TABLE IF NOT EXISTS detalhes_atestado (
        id {pk_type},
        ajuste_id INTEGER NOT NULL UNIQUE,
        data_inicio DATE NOT NULL,
        data_fim DATE NOT NULL,
        horas_abono VARCHAR(5) NULL,
        cid VARCHAR(10) NULL,
        nome_medico VARCHAR(100),
        crm_medico VARCHAR(30),
        arquivo_id INTEGER NOT NULL,
        FOREIGN KEY(ajuste_id) REFERENCES ajustes(id) ON DELETE CASCADE,
        FOREIGN KEY(arquivo_id) REFERENCES documentos_prontuario(id) ON DELETE RESTRICT
    );
    CREATE INDEX IF NOT EXISTS idx_atestados_periodo ON detalhes_atestado(data_inicio, data_fim);
    ```
* **Regras de Negócio e Sigilo Médico (LGPD Art. 11):**
  - O tipo de ajuste reaproveita o valor nativo `ABONO_ATESTADO` preexistente em `backend/domains/ptrp.py`.
  - O campo CID é estritamente opcional (Resolução CFM 1.658/2002).
  - Gestores operacionais visualizam na fila apenas a repercussão funcional (período e total de dias homologados).
  - O acesso ao anexo e CID é restrito ao papel `admin` ou usuários com permissão de saúde ocupacional. Toda visualização é registrada em `auditoria_lgpd`.
  - Se `data_inicio != data_fim`, o abono é obrigatoriamente por dias inteiros (`horas_abono` nulo). Se `data_inicio == data_fim`, permite-se definir `horas_abono`.
* **Endpoints:**
  - `POST /api/atestados`: Submissão de atestado com upload de arquivo (`UploadFile = File(...)` e metadados via `Form(...)`), validando extensões (PDF, PNG, JPEG, máx 10 MB).
  - `GET /api/atestados/meus`: Histórico de atestados do colaborador logado.
  - `GET /api/atestados/{id}`: Detalhamento de atestado com mascaramento de dados médicos para gestores.
  - `POST /api/atestados/{id}/decidir`: Decisão de aprovação ou recusa pelo DP/Gestor.

---

### 3.3. Módulo Central de Pendências (BFF Agregador)
* **Objetivo:** Painel unificado de triagem operacional para Gestores e DP.
* **Modelo de Dados de Inconsistências:**
  - Tabela indexada `inconsistencias_coleta` provisionada no Sprint 1:
    ```sql
    CREATE TABLE IF NOT EXISTS inconsistencias_coleta (
        id {pk_type},
        colaborador_id INTEGER NOT NULL,
        data TEXT NOT NULL,
        tipo_inconsistencia TEXT NOT NULL CHECK(tipo_inconsistencia IN ('BATIDA_IMPAR', 'JORNADA_INCOMPLETA', 'INTERVALO_IRREGULAR', 'INTERJORNADA_INSUFICIENTE')),
        descricao TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDENTE' CHECK(status IN ('PENDENTE', 'RESOLVIDA', 'IGNORADA')),
        resolvido_em TEXT NULL,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE
    );
    CREATE INDEX IF NOT EXISTS idx_inconsistencias_status ON inconsistencias_coleta(status, data);
    ```
* **Padrão de Consulta e Desempenho:**
  - O BFF não executa cálculos de ponto sob demanda no momento do carregamento da tela para evitar degradação $O(N \times M)$.
  - O endpoint de leitura realiza consultas indexadas diretas sobre as tabelas de projeção de cada domínio já existente no Sprint 1:
    1. Ajustes de Ponto PTRP (`ajustes` com status `PENDENTE`);
    2. Atestados Médicos (`detalhes_atestado` com `ajustes.status = 'PENDENTE'`);
    3. Inconsistências de Coleta (`inconsistencias_coleta` com status `PENDENTE`);
    4. Solicitações de Escala (`solicitacoes_escala` com status `PENDENTE`);
    5. Férias (`solicitacoes_ferias` integrada a partir do Sprint 3).
  - As ações de aprovação ou recusa invocam os endpoints dos agregados correspondentes: `POST /api/ajustes/{id}/aprovar`, `POST /api/escalas/solicitacoes/{id}/decidir` e `POST /api/ferias/solicitacoes/{id}/decidir`.
* **Endpoints:**
  - `GET /api/pendencias`: Resumo consolidado de contadores e listagem paginada com filtro por categoria e departamento.
  - `POST /api/pendencias/aprovar-lote`: Processamento em lote particionado por colaborador para itens pré-validados.

---

## 4. Fase 2: Assinatura Eletrônica & Compliance de Folha

### 4.1. Assinatura do Trabalhador & Versionamento Imutável
* **Objetivo:** Formalizar a entrega e o aceite do espelho mensal de ponto conforme Portaria MTP 671/2021 (Art. 83 e 84) e Lei 14.063/2020.
* **Modelo de Versionamento:**
  - O fechamento da competência gera o espelho consolidado versão 1 (`v1`) com hash SHA-256 (`hash_integridade_espelho`).
  - Caso o trabalhador conteste o espelho (`POST /api/espelho/contestar`), a versão contestada permanece inalterada com a justificativa de recusa.
  - Em caso de retificação aprovada pelo DP, emite-se um novo manifesto aditivo (`v2`), preservando a cadeia de custódia de ambas as versões na tabela `espelho_mensal` e na stream de eventos `espelho-{colaborador_id}-{mes_ano}`.

### 4.2. Contra-Assinatura do Empregador & Painel de Governança
* **Modelo de Dados (Extensão da tabela `espelho_mensal`):**
  - Campos adicionados via migração idempotente:
    - `assinado_gestor INTEGER DEFAULT 0`
    - `gestor_usuario_id INTEGER REFERENCES usuarios(id)`
    - `data_assinatura_gestor TEXT`
    - `ip_assinatura_gestor VARCHAR(45)`
    - `hash_contra_assinatura TEXT` (Computado como `SHA256(f"{hash_integridade_espelho}|GESTOR:{gestor_id}|DATA:{timestamp}|IP:{ip}")`)
    - `status_assinatura VARCHAR(20) DEFAULT 'PENDENTE'` (`PENDENTE`, `ASSINADO_COLABORADOR`, `CONTRA_ASSINADO`, `CONTESTADO`)
    - `motivo_contestacao TEXT`
* **Coexistência de Status:**
  - A coluna preexistente `status` rege exclusivamente a competência contábil (`ABERTO` / `FECHADO`).
  - A coluna nova `status_assinatura` rege a máquina de estados formal de assinatura e aceite do documento.
* **Máquina de Estados de Assinatura:**
  - `PENDENTE` -> `ASSINADO_COLABORADOR` -> `CONTRA_ASSINADO`
  - Ramificação: `PENDENTE` / `ASSINADO_COLABORADOR` -> `CONTESTADO` -> `RETIFICADO_V2`.
  - A contra-assinatura em lote rejeita automaticamente registros com status `CONTESTADO`.
* **Endpoints:**
  - `GET /api/assinaturas/painel/{mes_ano}`: Indicadores de adesão (% assinado) e lista de pendências por departamento.
  - `POST /api/espelho/assinar`: Assinatura do colaborador com confirmação de credenciais e IP.
  - `POST /api/espelho/contestar`: Registro formal de contestação pelo colaborador com justificativa.
  - `POST /api/assinaturas/gestor/contra-assinar-lote`: Contra-assinatura do gestor/empresa gerando `hash_contra_assinatura`.
  - `POST /api/assinaturas/lembretes/{mes_ano}`: Disparo de lembretes para colaboradores pendentes.

---

## 5. Fase 3: Ciclo de Vida do Trabalhador & DP

### 5.1. Módulo Gestão de Férias
* **Objetivo:** Gestão de períodos aquisitivos e solicitações de férias em conformidade com os artigos 129 a 145 da CLT.
* **Modelo de Dados:**
  - Tabela de períodos aquisitivos consolidados:
    ```sql
    CREATE TABLE IF NOT EXISTS periodos_aquisitivos (
        id {pk_type},
        colaborador_id INTEGER NOT NULL,
        inicio_aquisitivo DATE NOT NULL,
        fim_aquisitivo DATE NOT NULL,
        limite_concessivo DATE NOT NULL,
        dias_direito INTEGER DEFAULT 30,
        dias_gozados INTEGER DEFAULT 0,
        dias_saldo INTEGER DEFAULT 30,
        status VARCHAR(20) DEFAULT 'EM_ANDAMENTO',
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
        CONSTRAINT uq_colab_aquisitivo UNIQUE(colaborador_id, inicio_aquisitivo)
    );
    CREATE INDEX IF NOT EXISTS idx_aquisitivo_colab ON periodos_aquisitivos(colaborador_id, status);
    ```
  - Tabela de solicitações de gozo (stream `ferias-{solicitacao_id}`):
    ```sql
    CREATE TABLE IF NOT EXISTS solicitacoes_ferias (
        id {pk_type},
        colaborador_id INTEGER NOT NULL,
        data_inicio DATE NOT NULL,
        data_fim DATE NOT NULL,
        dias_gozo INTEGER NOT NULL,
        abono_pecuniario BOOLEAN DEFAULT FALSE,
        dias_abono INTEGER DEFAULT 0,
        status VARCHAR(20) DEFAULT 'PENDENTE',
        stream_version INTEGER NOT NULL DEFAULT 1,
        analisado_por_usuario_id INTEGER,
        analisado_em {timestamp_type},
        justificativa_decisao TEXT,
        criado_em {timestamp_type} DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
        FOREIGN KEY(analisado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
    );
    CREATE INDEX IF NOT EXISTS idx_ferias_colab_status ON solicitacoes_ferias(colaborador_id, status);
    ```
* **Regras CLT Validadas:**
  - Até 3 períodos fracionados (um período >= 14 dias; nenhum < 5 dias - Art. 134 § 1º).
  - Trava de início nos 2 dias que antecedem feriado ou DSR (Art. 134 § 3º).
  - Abono pecuniário de venda de até 1/3 dos dias de direito (Art. 143).
  - Alerta preventivo com 60 e 30 dias de antecedência do término do período concessivo.
* **Endpoints:**
  - `GET /api/ferias/saldo`: Consulta do saldo de dias e períodos aquisitivos/concessivos do colaborador.
  - `POST /api/ferias/solicitacoes`: Submissão de pedido de férias com validação das regras CLT.
  - `GET /api/ferias/solicitacoes`: Listagem de solicitações (colaborador vê as suas; gestor vê a equipe).
  - `POST /api/ferias/solicitacoes/{id}/decidir`: Aprovação ou recusa formal com justificativa.

---

### 5.2. Módulo GED (Prontuário Digital do Trabalhador)
* **Objetivo:** Custódia e consulta de anexos médicos, termos contratuais e espelhos mensais assinados.
* **Diretiva de Armazenamento Seguro:**
  - Diretório raiz configurável via variável de ambiente: `STORAGE_PATH = os.getenv("STORAGE_PATH", "./storage/prontuario")`.
  - Inicialização defensiva com `os.makedirs(STORAGE_PATH, exist_ok=True)`.
  - Prevenção contra Directory Traversal: uso de `os.path.basename` para o nome de arquivo físico e validação estrita:
    `os.path.commonpath([STORAGE_PATH, abs_target_file]) == STORAGE_PATH`.
* **Categorias de Documentos:**
  1. `ATESTADOS_MEDICOS`: Atestados e comprovantes de ausência.
  2. `ESPELHOS_PONTO`: Espelhos mensais fechados com hash SHA-256.
  3. `TERMOS_CONTRATOS`: Contrato de trabalho, termo LGPD e acordos de compensação.
* **Modelo de Dados (Tabela `documentos_prontuario`):**
  ```sql
  CREATE TABLE IF NOT EXISTS documentos_prontuario (
      id {pk_type},
      empresa_id INTEGER NOT NULL,
      colaborador_id INTEGER NOT NULL,
      categoria VARCHAR(50) NOT NULL,
      titulo TEXT NOT NULL,
      arquivo_caminho TEXT NOT NULL,
      arquivo_nome TEXT NOT NULL,
      arquivo_mime TEXT NOT NULL,
      arquivo_bytes INTEGER NOT NULL,
      visivel_colaborador BOOLEAN DEFAULT TRUE,
      criado_em {timestamp_type} DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
      FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE
  );
  CREATE INDEX IF NOT EXISTS idx_prontuario_colab_cat ON documentos_prontuario(colaborador_id, categoria);
  ```
* **Endpoints:**
  - `GET /api/documentos`: Listagem de documentos acessíveis conforme papel do usuário.
  - `GET /api/documentos/{id}/download`: Download autenticado com verificação de permissão e registro em `auditoria_lgpd`.
  - `POST /api/documentos/upload`: Upload de arquivo administrativo com validação de formato e tamanho.

---

### 5.3. Módulo Admissão Digital
* **Objetivo:** Pré-cadastro digital de novos colaboradores com preenchimento de dados complementares e envio de fotos de documentos antes do início do contrato.
* **Modelo de Dados (Tabela `processos_admissao`):**
  ```sql
  CREATE TABLE IF NOT EXISTS processos_admissao (
      id {pk_type},
      empresa_id INTEGER NOT NULL,
      token_hash VARCHAR(128) NOT NULL UNIQUE,
      email_candidato VARCHAR(120) NOT NULL,
      nome_candidato VARCHAR(120),
      cpf_candidato VARCHAR(14),
      cargo_previsto VARCHAR(100) NOT NULL,
      departamento_previsto VARCHAR(100) NOT NULL,
      salario_proposto DECIMAL(10,2),
      turno_trabalho_id INTEGER,
      dados_cadastrais_json TEXT,
      documentos_anexos_json TEXT,
      status VARCHAR(20) DEFAULT 'CONVITE_ENVIADO',
      expira_em {timestamp_type} NOT NULL,
      criado_por_usuario_id INTEGER,
      colaborador_criado_id INTEGER,
      criado_em {timestamp_type} DEFAULT CURRENT_TIMESTAMP,
      concluido_em {timestamp_type} NULL,
      FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE,
      FOREIGN KEY(turno_trabalho_id) REFERENCES turnos_trabalho(id) ON DELETE SET NULL,
      FOREIGN KEY(criado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
      FOREIGN KEY(colaborador_criado_id) REFERENCES colaboradores(id) ON DELETE SET NULL
  );
  CREATE INDEX IF NOT EXISTS idx_admissao_token_hash ON processos_admissao(token_hash);
  CREATE INDEX IF NOT EXISTS idx_admissao_status ON processos_admissao(status);
  ```
* **Endpoints:**
  - `POST /api/admissoes`: Criação do processo de pré-cadastro e geração do link seguro tokenizado (expiração em 7 dias).
  - `GET /api/admissoes/publico/{token}`: Obtenção dos campos obrigatórios da vaga pelo candidato com rate-limit (sem retornar dados sensíveis preenchidos).
  - `POST /api/admissoes/publico/{token}/submeter`: Envio da ficha e fotos de documentos pelo candidato (uso único).
  - `GET /api/admissoes`: Painel do DP com listagem e status dos processos de admissão.
  - `POST /api/admissoes/{id}/efetivar`: Conversão atômica (ACID) do processo em registro de `colaboradores`, arquivamento no prontuário e geração de convite.

---

## 6. Plano de Entregas & Implementação Sequencial

### 6.1. Invariantes de Engenharia & Governança de Execução
1. **Governança Git/GitHub:** Cada sprint é precedido da criação de sua respectiva Issue no repositório GitHub (`Varto-Kai/sistema-de-pontos`). Os commits devem referenciar as issues (`closes #XX`).
2. **Ambiente de Testes Limpo:** O script `python reset_ambiente.py` é a única autoridade para expurgar e reidratar a base de testes, devendo conter todas as novas tabelas transacionais e satélites.
3. **Dual Dialect Estrito:** Toda migração deve ser executada de forma idempotente em `backend/database.py`, suportando nativamente tanto PostgreSQL 16 (produção/docker) quanto SQLite `:memory:` (suíte pytest).
4. **Event Sourcing no Core:** Alterações de estado transacionais persistem eventos imutáveis em `event_store` com Optimistic Concurrency Control (`version`).

---

### 6.2. Sprint 1 (Fase 1: Fundação de Pessoas, GED Base, Atestados no PTRP & Central de Pendências)

* **Resoluções Aplicadas:**
  - `BLK-01`: DDL de `documentos_prontuario` provisionado no `backend/database.py` no início do Sprint 1 para satisfazer a chave estrangeira de `detalhes_atestado`.
  - `BLK-02`: Endpoint `GET /api/colaboradores` migrado de `backend/routers/auth_lgpd.py` para `backend/routers/colaboradores.py` mantendo contrato exato para consumo por `UserInviteManagement.tsx`.
  - `MAJ-01`: DDL de `inconsistencias_coleta` provisionado e integrado às pendências de triagem.
  - `MAJ-03`: `reset_ambiente.py` atualizado com as 3 novas tabelas.
  - `MAJ-04`: Remoção completa e segura de `/admin/migracao` e arquivos da Solides.
  - `NIT-01`: Reúso de `ABONO_ATESTADO` em `backend/domains/ptrp.py`.

#### Matriz de Modificações no Código

##### Backend
* `[Modify] backend/database.py`:
  - Migração idempotente para adicionar colunas em `colaboradores` (`data_admissao`, `data_nascimento`, `telefone`, `status_contratual`, `data_desligamento`, `salario_base`, `tipo_contrato`).
  - Provisão DDL da tabela de custódia `documentos_prontuario`.
  - Provisão DDL da tabela satélite `detalhes_atestado`.
  - Provisão DDL da tabela de inconsistências `inconsistencias_coleta`.
* `[Create] backend/core/storage.py`:
  - Helper de armazenamento físico com verificação estrita de path traversal via `os.path.commonpath`.
* `[Create] backend/domains/colaboradores.py`:
  - Regras de negócio de cadastro, atualização de contrato e revogação de acessos em caso de desligamento.
* `[Create] backend/routers/colaboradores.py`:
  - Endpoints REST para `/api/colaboradores` (`GET`, `POST`, `GET /{id}`, `PUT /{id}`, `PATCH /{id}/status`).
* `[Modify] backend/routers/auth_lgpd.py`:
  - Remoção de `GET /api/colaboradores` para evitar duplicidade de rotas no FastAPI.
* `[Modify] backend/domains/ptrp.py`:
  - Lógica de processamento de atestados médicos integrando evento `AtestadoSubmetido` e `AtestadoDecidido` no `event_store` com stream `atestado-{id}`.
* `[Modify] backend/routers/ptrp.py`:
  - Endpoints `POST /api/atestados` (upload multipart), `GET /api/atestados/meus`, `GET /api/atestados/{id}` e `POST /api/atestados/{id}/decidir`.
* `[Create] backend/domains/pendencias.py`:
  - Agregação unificada de pendências consultando `ajustes`, `detalhes_atestado`, `inconsistencias_coleta` e `solicitacoes_escala`.
* `[Create] backend/routers/pendencias.py`:
  - Endpoints `/api/pendencias` (`GET` e `POST /aprovar-lote`).
* `[Delete] backend/routers/migracao.py` & `[Delete] backend/domains/migracao.py`:
  - Descontinuação da ingestão de planilhas Solides.
* `[Modify] backend/main.py`:
  - Registro dos novos routers `colaboradores` e `pendencias`; desregistro de `migracao`.
* `[Modify] reset_ambiente.py`:
  - Adição de `documentos_prontuario`, `detalhes_atestado` e `inconsistencias_coleta` à lista de limpeza de tabelas.

##### Frontend
* `[Create] frontend/src/features/colaboradores/pages/ColaboradoresPage.tsx`:
  - Listagem de colaboradores com filtros por departamento, status, pesquisa e drawer de cadastro/edição.
* `[Create] frontend/src/features/atestados/components/AtestadoSubmitModal.tsx`:
  - Modal com formulário de envio de atestado médico (datas, CID opcional, CRM e upload de anexo).
* `[Modify] frontend/src/features/timesheet/pages/TimesheetPage.tsx`:
  - Adição da aba "Atestados & Afastamentos" com histórico e acionamento do modal de envio.
* `[Create] frontend/src/features/pendencias/pages/CentralPendenciasPage.tsx`:
  - Painel de triagem unificado com cards por categoria, filtros rápidos e aprovação em lote.
* `[Modify] frontend/src/components/layout/AppSidebar.tsx` & `[Modify] frontend/src/App.tsx`:
  - Adição de rotas `/colaboradores` e `/pendencias`.
  - Remoção definitiva da rota e link de `/admin/migracao`.
* `[Modify] frontend/src/features/admin/pages/UserInviteManagement.tsx`:
  - Remoção do botão e gatilho do modal de migração Solides.
* `[Delete] frontend/src/features/admin/components/SolidesMigrationModal.tsx` & `[Delete] frontend/src/features/admin/pages/MigrationPage.tsx`:
  - Exclusão dos componentes legados da Solides.

##### Testes Automatizados & Asserções
* `[Create] tests/test_colaboradores.py`:
  - `test_listar_colaboradores_sucesso`: valida retorno de lista preservando compatibilidade para convites.
  - `test_criar_colaborador_admin`: cadastra novo funcionário com dados contratuais.
  - `test_desligar_colaborador_revoga_credenciais`: valida que `status_contratual = 'DESLIGADO'` revoga credenciais offline.
  - `test_salario_base_omitido_para_colaborador`: valida mascaramento do campo `salario_base` para papéis não-admin.
* `[Create] tests/test_atestados.py`:
  - `test_submeter_atestado_sucesso`: upload multipart gravando em `documentos_prontuario` e `detalhes_atestado`.
  - `test_cid_opcional_conformidade_cfm`: submissão bem-sucedida sem fornecer CID.
  - `test_sigilo_medico_gestor_nao_ve_cid`: gestor operacional recebe CID nulo na API de detalhamento.
  - `test_aprovar_atestado_gera_abono_ptrp`: aprovação reflete em abono de falta no espelho de ponto.
* `[Create] tests/test_pendencias.py`:
  - `test_obter_resumo_pendencias`: consolida contagens corretas de ajustes, atestados e escalas.
  - `test_aprovar_lote_pendencias`: processa lote atômico de aprovação para múltiplos itens.

---

### 6.3. Sprint 2 (Fase 2: Assinatura Eletrônica, Contra-Assinatura do Gestor & Compliance de Folha)

* **Resoluções Aplicadas:**
  - `NIT-02`: Separação formal de `status` (competência contábil) e `status_assinatura` (máquina de entrega/aceite).
  - Versionamento aditivo imutável de espelhos (`v1` contestado -> `v2` retificado com emissão de novo manifesto SHA-256 no `event_store`).
  - Geração de `hash_contra_assinatura` com integridade criptográfica.

#### Matriz de Modificações no Código

##### Backend
* `[Modify] backend/database.py`:
  - Migração idempotente para adicionar campos em `espelho_mensal` (`assinado_gestor`, `gestor_usuario_id`, `data_assinatura_gestor`, `ip_assinatura_gestor`, `hash_contra_assinatura`, `status_assinatura`, `motivo_contestacao`).
* `[Modify] backend/domains/ptrp.py`:
  - Implementação das funções de contestação de folha (`contestar_espelho_mensal`), contra-assinatura individual e em lote (`contra_assinar_espelho_gestor`, `contra_assinar_lote_gestor`), cálculo do hash composto e disparo de lembretes.
* `[Modify] backend/routers/ptrp.py`:
  - Adição dos endpoints:
    - `POST /api/espelho/contestar`
    - `POST /api/assinaturas/gestor/contra-assinar-lote`
    - `GET /api/assinaturas/painel/{mes_ano}`
    - `POST /api/assinaturas/lembretes/{mes_ano}`

##### Frontend
* `[Modify] frontend/src/features/timesheet/pages/TimesheetPage.tsx`:
  - Enriquecimento da aba "Assinar Folha" com botão de contestação formal (modal com justificativa obrigatória) e histórico de versões do espelho (`v1`, `v2`).
* `[Create] frontend/src/features/assinaturas/pages/PainelAssinaturasPage.tsx`:
  - Painel de governança do DP com taxa percentual de adesão, filtros por status (`PENDENTE`, `ASSINADO_COLABORADOR`, `CONTRA_ASSINADO`, `CONTESTADO`), contra-assinatura em lote com seleção múltipla e botão de disparo de lembretes.
* `[Modify] frontend/src/components/layout/AppSidebar.tsx` & `[Modify] frontend/src/App.tsx`:
  - Registro da rota `/assinaturas` para gestores e administradores.

##### Testes Automatizados & Asserções
* `[Create] tests/test_assinaturas.py`:
  - `test_assinar_espelho_colaborador`: valida hash SHA-256 e status `ASSINADO_COLABORADOR`.
  - `test_contestar_espelho_com_motivo`: transiciona status para `CONTESTADO` e rejeita contra-assinatura em lote.
  - `test_contra_assinatura_gestor_gera_hash_composto`: valida cálculo determinístico de `hash_contra_assinatura`.
  - `test_retificacao_gera_v2_preserva_v1`: valida que retificação emite versão 2 sem sobrescrever versão 1.

---

### 6.4. Sprint 3 (Fase 3: Gestão de Férias CLT, Prontuário Digital Completo & Admissão Digital)

* **Resoluções Aplicadas:**
  - `MAJ-05`: Inclusão explícita de `solicitacoes_ferias` e stream `ferias-{solicitacao_id}` junto com `periodos_aquisitivos`.
  - `MAJ-06`: Configuração de `STORAGE_PATH`, criação segura com `os.makedirs` e proteção contra Directory Traversal via `os.path.commonpath`.
  - Esteira de Admissão Digital completa com link tokenizado seguro de uso único e conversão atômica em colaborador.

#### Matriz de Modificações no Código

##### Backend
* `[Modify] backend/database.py`:
  - Provisão DDL de `periodos_aquisitivos`.
  - Provisão DDL de `solicitacoes_ferias`.
  - Provisão DDL de `processos_admissao`.
* `[Modify] reset_ambiente.py`:
  - Adição de `periodos_aquisitivos`, `solicitacoes_ferias` e `processos_admissao` à lista de limpeza.
* `[Create] backend/domains/ferias.py`:
  - Motor de validação CLT (Arts. 129 a 145): fracionamento em até 3 períodos (>=14d, nenhum <5d), trava de início pré-DSR/feriado, cálculo de abono pecuniário (máx 10d), e alerta preventivo de término do período concessivo.
  - Emissão de eventos `FeriasSolicitadas` e `FeriasDecididas` na stream `ferias-{solicitacao_id}`.
* `[Create] backend/routers/ferias.py`:
  - Endpoints `/api/ferias/saldo`, `POST /api/ferias/solicitacoes`, `GET /api/ferias/solicitacoes`, `POST /api/ferias/solicitacoes/{id}/decidir`.
* `[Modify] backend/routers/pendencias.py`:
  - Integração das solicitações de férias pendentes na Central de Pendências do DP.
* `[Create] backend/domains/documentos.py`:
  - Gestão de prontuário eletrônico: upload, categorização (`ATESTADOS_MEDICOS`, `ESPELHOS_PONTO`, `TERMOS_CONTRATOS`), controle de acesso por papel e auditoria LGPD.
* `[Create] backend/routers/documentos.py`:
  - Endpoints `GET /api/documentos`, `GET /api/documentos/{id}/download` (stream autenticado com verificação de caminho) e `POST /api/documentos/upload`.
* `[Create] backend/domains/admissoes.py`:
  - Pré-cadastro com token SHA-256 (validade de 7 dias), ficha cadastral pública e efetivação ACID em `colaboradores` com provisionamento opcional de convite.
* `[Create] backend/routers/admissoes.py`:
  - Endpoints `POST /api/admissoes`, `GET /api/admissoes/publico/{token}`, `POST /api/admissoes/publico/{token}/submeter`, `GET /api/admissoes` e `POST /api/admissoes/{id}/efetivar`.
* `[Modify] backend/main.py`:
  - Registro dos novos routers `ferias`, `documentos` e `admissoes`.

##### Frontend
* `[Create] frontend/src/features/ferias/pages/GestaoFeriasPage.tsx`:
  - Painel de gestão de férias com saldo de dias, linha do tempo dos períodos aquisitivos/concessivos, alertas de dobra e tabela de solicitações da equipe.
* `[Modify] frontend/src/features/timesheet/pages/TimesheetPage.tsx`:
  - Ativação da aba "Minhas Férias" para visualização de saldo e submissão de pedidos pelo colaborador.
* `[Create] frontend/src/features/documentos/pages/ProntuarioDigitalPage.tsx`:
  - Repositório de documentos com filtros por categoria, busca e download autenticado.
* `[Create] frontend/src/features/documentos/pages/MeusDocumentosPage.tsx`:
  - Visão simplificada para colaboradores consultarem seus termos e espelhos assinados.
* `[Create] frontend/src/features/admissoes/pages/AdmissaoDigitalPage.tsx`:
  - Painel do DP para acompanhar pré-cadastros, links de convite e efetivação atômica de admissões.
* `[Create] frontend/src/features/admissoes/pages/CandidatoAdmissaoPublicPage.tsx`:
  - Página pública isolada (fora do layout autenticado) para preenchimento de ficha e upload de documentos pelo candidato.
* `[Modify] frontend/src/components/layout/AppSidebar.tsx` & `[Modify] frontend/src/App.tsx`:
  - Adição das rotas `/ferias`, `/gestao/documentos`, `/meus-documentos`, `/admissoes` e rota pública `/admissao/:token`.

##### Testes Automatizados & Asserções
* `[Create] tests/test_ferias.py`:
  - `test_fracionamento_valido_clt`: aprova divisão em períodos conformes com CLT (ex: 15d + 10d + 5d).
  - `test_fracionamento_invalido_rejeita`: rejeita período menor que 5 dias ou ausência de período >= 14 dias.
  - `test_trava_inicio_dois_dias_antes_dsr`: impede início de férias na quinta ou sexta-feira para escala regular com DSR no domingo.
  - `test_abono_pecuniario_limite_um_terco`: rejeita venda superior a 10 dias de férias.
* `[Create] tests/test_documentos.py`:
  - `test_upload_documento_prontuario`: upload e persistência segura com cálculo de SHA-256.
  - `test_download_seguro_e_auditoria_lgpd`: valida registro de visualização em `auditoria_lgpd`.
  - `test_bloqueio_path_traversal`: tentativa de acessar `../../etc/passwd` retorna HTTP 400/403.
* `[Create] tests/test_admissoes.py`:
  - `test_gerar_processo_admissao`: cria processo e token de 7 dias.
  - `test_submissao_candidato_uso_unico`: candidato preenche ficha e link se torna utilizado.
  - `test_efetivar_admissao_cria_colaborador`: conversão ACID popula `colaboradores` e gera convite de acesso.

---

### 6.5. Matriz Consolidada de Verificação e Rollback Safety

1. **Idempotência DDL:** Todas as alterações estruturais em `backend/database.py` utilizam a cláusula `IF NOT EXISTS` para criação de tabelas e o padrão de inspeção defensiva via `try/except` para migrações em colunas existentes, garantindo que reinicializações do servidor nunca corrompam o estado do banco.
2. **Procedimento de Rollback:** Caso ocorra aborto no desenvolvimento de um sprint, o estado prévio pode ser restaurado imediatamente executando `python reset_ambiente.py`, que limpa as tabelas transacionais e satélites preservando os dados Day-Zero configurados.
3. **Validação de Suíte:** Ao final de cada sprint, toda a suíte de testes (`pytest`) deve rodar com 100% de aprovação antes do merge e do fechamento da Issue correspondente no GitHub.
