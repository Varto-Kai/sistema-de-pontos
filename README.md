# Kairós — Sistema de Ponto Eletrônico e Gestão de RH/DP

O **Kairós** é uma plataforma corporativa completa para **registro eletrônico de ponto (REP-P)**, **tratamento e fechamento de jornada (PTRP)** e **rotinas de Departamento Pessoal (DP)**. O sistema calcula automaticamente horas trabalhadas, tolerâncias CLT (Art. 58), intervalos intrajornada (Art. 71), adicional noturno e hora ficta reduzida (Art. 73), horas extras (50% e 100%) e banco de horas, em total conformidade com a **Portaria MTP nº 671/2021** e a **LGPD**.

> **Procurando um guia simples para usar o sistema no dia a dia?**
> Acesse o **[Manual do Usuário (sem termos técnicos)](docs/MANUAL_DE_USO_PLATAFORMA.md)** — feito passo a passo para colaboradores, gestores e RH.

---

## 1. Principais Funcionalidades

### Registro de Ponto & Totens (REP-P)
- **Coleta Livre e Irrestrita (Portaria 671):** o sistema nunca bloqueia a marcação do colaborador por horário, atraso ou escala; ocorrências são registradas passivamente para avaliação posterior.
- **Modo Offline Seguro:** marcações feitas sem internet são assinadas criptograficamente no dispositivo (sem salvar senha em texto plano) e sincronizadas automaticamente ao reconectar.
- **Totem / Quiosque Multi-Filiais (`/totem`):** modo quiosque para tablets e estações compartilhadas com **reconhecimento facial touchless**, fallback por **CPF/Matrícula + PIN numérico** e contingência offline em lote.
- **Gestão da Frota de Totens (`/admin/totens`):** pareamento por token, monitoramento e auditoria visual das marcações por filial.

### Rotinas de Gestão & Departamento Pessoal (PTRP & DP)
- **Dashboard de Telemetria (`/dashboard`)** e **Central de Pendências (`/pendencias`):** visão consolidada de presença, alertas de marcações ímpares, solicitações e pendências operacionais.
- **Espelho de Ponto (`/espelho`) e Assinatura Eletrônica (`/assinaturas`):** conferência diária/mensal de jornada, saldo de banco de horas e controle de assinatura eletrônica da folha.
- **Painel Gestor / PTRP (`/ptrp`):** aprovação ou recusa de pedidos de ajuste de ponto e atestados médicos (com sigilo de CID conforme LGPD).
- **Escalas & Plantões (`/escalas`):** planejamento de jornadas (5x2, 6x1, 12x36) e gestão de trocas/solicitações.
- **Gestão de Colaboradores (`/colaboradores`):** cadastro de funcionários, vinculação de turnos, biometria facial e PIN de ponto.
- **Gestão de Férias CLT (`/ferias`):** controle de períodos aquisitivos, solicitações e aprovações.
- **Admissão Digital (`/admissoes` e `/admissao/:token`):** envio de link público para o candidato preencher dados e enviar documentos antes do primeiro dia.
- **Prontuário Digital GED (`/gestao/documentos`) e Meus Documentos (`/meus-documentos`):** envio, organização e assinatura eletrônica de documentos trabalhistas.
- **Convites & Acessos (`/admin/convites` e `/onboarding`):** provisionamento de usuários por convite temporário e importação de dados de sistemas legados (ex: Sólides Ponto).

### Compliance Fiscal & Auditoria
- **Cadeia Criptográfica Inviolável (`/admin`):** encadeamento **SHA-256** e Número Sequencial de Registro (**NSR**) contínuo, com auditoria de integridade em tempo real.
- **Exportações Oficiais:** geração de **AFD** (Arquivo Fonte de Dados — Tipos 1, 7 e 9), **AEJ** (Arquivo Eletrônico de Jornada) e exportação de rubricas para folha de pagamento.
- **Fechamento e Reabertura de Competências:** trava mensal auditável com histórico completo.

---

## 2. Arquitetura & Stack Tecnológica

O Kairós adota uma arquitetura de **Monólito Modular** com **Clean Architecture** (inversão de dependência via Ports & Adapters) e **Event Sourcing + CQRS** no Core Transacional (ADR-006):

- **Backend:** Python 3.12+ com **FastAPI**, **Uvicorn**, **Pydantic v2** e **SQLAlchemy 2.0**.
  - Motores de domínio puros: `CalculationEngine`, `SecurityEngine` e `Portaria671AFD`.
  - Persistência: **PostgreSQL 16** em produção/Docker ou **SQLite** local com fallback automático (`pontos.db`).
  - Core Transacional orientado a eventos imutáveis (`event_store` com controle de concorrência otimista e projeções de leitura).
- **Frontend:** **Vite 6** + **React 19** + **TypeScript** + **Tailwind CSS v4**, organizado por domínio em `frontend/src/features/`.
  - Estado e dados: **TanStack Query v5**, **Zustand**, **React Router v7**, **Radix UI** e **Recharts**.
  - Identidade Visual: tema **Deep Oceanic Cyan** com alternância nativa entre **Modo Claro e Modo Escuro**, tipografia unificada em `Manrope` e registros técnicos/fiscais em `Fira Code`.
- **Segurança & LGPD:** autenticação JWT, controle de acesso por perfil (RBAC: `colaborador`, `gestor`, `admin`), termo de consentimento LGPD no primeiro acesso e sigilo de dados médicos sensíveis.

---

## 3. Como Iniciar o Sistema

### Opção A: Via Docker Compose (Recomendado)
Sobe automaticamente **PostgreSQL 16**, **Backend FastAPI** e **Frontend Nginx/React**. Para subir com 1 clique (e auto-geração segura de chave):

```bash
# Windows
.\docker-start.bat

# Linux / macOS
./docker-start.sh
```

Ou pelo comando direto:
```bash
python tools/ensure_secret_key.py
docker compose up -d --build
```

- **Aplicação Web:** `http://localhost:3000`
- **API / Swagger:** `http://localhost:8000/docs`

> Para mais detalhes de variáveis de ambiente e deploy, consulte [docs/DEPLOY_DOCKER.md](docs/DEPLOY_DOCKER.md).

### Opção B: Execução Local (Desenvolvimento)

#### 1. Backend (API FastAPI)
Certifique-se de ter o **Python 3.12+** instalado:

```bash
pip install -r requirements.txt
python run.py
```
*(No Windows, você também pode iniciar dando dois cliques em `run.bat`.)*

- **API ativa em:** `http://localhost:8000`
- **Documentação interativa da API:** `http://localhost:8000/docs`

#### 2. Frontend (Vite + React)
Certifique-se de ter o **Node.js v20+** instalado:

```bash
cd frontend
npm install
npm run dev
```

- **Interface web ativa em:** `http://localhost:5173` (com proxy automático para a API na porta `8000`).

Para gerar o build de produção do frontend:
```bash
cd frontend
npm run build
```

---

## 4. Contas Prontas para Teste

O ambiente local já vem pré-carregado com perfis prontos para testar todas as áreas do sistema:

| Perfil | E-mail | Senha | O que este perfil acessa |
| :--- | :--- | :--- | :--- |
| **Colaborador (Horário Comercial)** | `colaborador@kairos.com.br` | `colab123` | Bater ponto, consultar/assinar espelho de ponto, ver documentos e pedir ajustes. |
| **Colaborador (Plantonista Noturno)** | `carlos@kairos.com.br` | `carlos123` | Primeiro acesso com termo LGPD pendente e jornada 12x36 noturna (adicional noturno e hora ficta). |
| **Colaborador (Frota / 12x36)** | `lucas.silva@vanguardalog.com.br` | `demo123` | Jornada operacional 12x36 diurna para testes de escala e espelho. |
| **Gestora de RH / DP** | `gestor@kairos.com.br` | `gestor123` | Dashboard, Central de Pendências, Painel Gestor (PTRP), Escalas, Férias, Colaboradores, GED e Totens. |
| **Administrador / Auditor** | `admin@kairos.com.br` | `admin123` | Acesso total, incluindo Auditoria Fiscal (SHA-256, AFD/AEJ), Admissão Digital e Convites/Acessos. |

---

## 5. Roteiro Rápido de Exploração (5 minutos)

1. **Alterne o Tema Visual:** clique no ícone de **Sol / Lua** no topo da tela para testar o Modo Claro e o Modo Escuro.
2. **Registre um Ponto (Colaborador):** acesse `/` (`colaborador@kairos.com.br`), informe sua senha e clique em **Registrar**.
3. **Teste o Espelho de Ponto:** abra `/espelho` para conferir as batidas do mês, o saldo de horas e a assinatura eletrônica.
4. **Aprove Pendências (Gestor):** entre com `gestor@kairos.com.br`, abra `/pendencias` e `/ptrp` para analisar solicitações, atestados e escalas.
5. **Explore o Totem:** acesse `/totem` (ou configure um totem em `/admin/totens`) para ver a coleta em modo quiosque (facial ou PIN).
6. **Auditoria Fiscal (Admin):** entre com `admin@kairos.com.br` e acesse `/admin` para validar a integridade da cadeia SHA-256 e baixar os arquivos **AFD** e **AEJ**.

---

## 6. Testes Automatizados e Reset do Ambiente

Para executar a suíte de testes automatizados (backend e regras fiscais):

```bash
pytest
```

Para restaurar o banco de dados local ao estado **limpo de fábrica (Pristine)** — zerando batidas/eventos de teste e preservando os cadastros e usuários base:

```bash
python reset_ambiente.py
```

---

## 7. Documentação do Projeto

- **[Manual do Usuário (Guia Simples e Acessível)](docs/MANUAL_DE_USO_PLATAFORMA.md)** — passo a passo sem termos técnicos para colaboradores, gestores e RH.
- **[Deploy com Docker](docs/DEPLOY_DOCKER.md)** — instruções de containers, banco PostgreSQL e variáveis de ambiente.
- **[Arquitetura e Regras de Negócio](docs/ARQUITETURA_REGRAS_NEGOCIO.md)** — detalhamento técnico dos domínios e conformidade CLT/Portaria 671.
- **[Constituição do Projeto](docs/CONSTITUICAO.md)** e **[ADRs](docs/adr/)** — decisões arquiteturais registradas (Clean Architecture, Credencial Offline, Event Sourcing/CQRS, Totem Facial).

---

## 8. Para Quem Vai Contribuir com Código

Todo commit neste repositório precisa referenciar uma issue do GitHub (ex.: `closes #138` ou `refs #138`).

1. Ative a verificação automática de commit uma vez no seu clone:
   ```bash
   git config core.hooksPath .githooks
   ```
2. Utilize o utilitário oficial para criar, consultar e encerrar issues:
   ```bash
   python tools/gh_issues.py list --state open
   python tools/gh_issues.py create --title "TASK-XXX: Título da tarefa" --body "Descrição"
   python tools/gh_issues.py close <numero>
   ```
3. Após rodar `pytest`, execute `python reset_ambiente.py` para manter o banco local limpo.
