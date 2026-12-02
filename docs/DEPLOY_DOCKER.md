# Guia Operacional de Deploy & Execução com Docker

> **Status:** Configuração validada e pronta para execução assim que o Docker estiver instalado na máquina.  
> **Comando de inicialização:** `docker compose up -d`

---

## 1. Visão Geral da Arquitetura de Contêineres

O Kairós foi totalmente conteinerizado utilizando uma arquitetura multi-serviço desacoplada:

```
[Cliente / Navegador]
         │ (Porta 3000 / 80)
         ▼
 ┌───────────────┐
 │   Frontend    │ Nginx (Reverse Proxy & Cache de Estáticos)
 └───────┬───────┘
         │ /api/* (Porta 8000)
         ▼
 ┌───────────────┐
 │    Backend    │ FastAPI (Python 3.12 + Event Sourcing + MTP 671)
 └───────┬───────┘
         │ (Porta 5432)
         ▼
 ┌───────────────┐
 │  Banco / Store│ PostgreSQL 16 Alpine (Dados Fiscais & Event Store)
 └───────────────┘
```

---

## 2. Pré-requisitos (Quando o Docker for instalado)

* Docker Engine versão 24.0+ ou Docker Desktop.
* Docker Compose plugin (v2).

---

## 3. Passo a Passo para Inicialização Rápida (1-Click)

### Passo 1: Configurar Variáveis de Ambiente
Copie o arquivo de exemplo para o arquivo `.env`:
```bash
# No Windows PowerShell:
Copy-Item .env.example .env

# No Linux/macOS:
cp .env.example .env
```
Em seguida, gere uma chave secreta forte e preencha `KAIROS_SECRET_KEY=` no `.env` (sem ela, o container não sobe em produção):
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Passo 2: Subir o Ambiente Completo
Execute o script de inicialização automática de 1 clique (que garante a existência do `.env` e auto-gera uma `KAIROS_SECRET_KEY` criptográfica forte caso você não tenha preenchido):
```bash
# No Windows:
.\scripts\docker-start.bat

# No Linux/macOS:
chmod +x scripts/docker-start.sh
./scripts/docker-start.sh
```

Ou, se preferir o comando nativo direto do Docker:
```bash
python scripts/ensure_secret_key.py
docker compose up -d --build
```

O Docker Compose cuidará da ordem correta:
1. Sobe o container `kairos-postgres-16` e aguarda o healthcheck (`pg_isready`).
2. Constrói e inicializa o `kairos-backend`: o `scripts/entrypoint.sh` executa `alembic upgrade head` (com parada imediata em caso de falha) antes de subir os workers da aplicação, e o servidor executa o provisionamento Day-Zero (`INITIAL_ADMIN_EMAIL`). Em produção (`AUTO_MIGRATE=false`), a aplicação nunca altera o schema por conta própria.
3. Constrói o bundle estático do frontend no Node 20 e inicia o `kairos-frontend` servindo em Nginx na porta `3000`.

### Migração de Banco Preexistente (Baseline)
Se o banco PostgreSQL já tiver sido criado anteriormente pelo antigo `init_db()`, marque a revisão inicial antes do primeiro deploy com Alembic para evitar erros de tabelas já existentes:
```bash
docker compose run --rm --no-deps --entrypoint "" backend alembic stamp 0001_schema_inicial
```

### Passo 3: Acessar a Aplicação
* **Frontend:** [http://localhost:3000](http://localhost:3000)
* **Backend API Docs (Swagger):** [http://localhost:8000/docs](http://localhost:8000/docs)
* **Healthcheck:** [http://localhost:8000/api/health](http://localhost:8000/api/health)

---

## 4. Comandos de Manutenção & Operação

### Visualizar Logs em Tempo Real
```bash
docker compose logs -f backend
docker compose logs -f frontend
```

### Executar a Suíte de Testes dentro do Contêiner
```bash
docker compose exec backend pytest
```

### Resetar Banco de Dados para Estado Limpo (Pristine)
```bash
docker compose exec backend python reset_ambiente.py
```

### Parar os Serviços Preservando Dados
```bash
docker compose down
```

### Parar e Limpar Todos os Volumes (Reset Total)
```bash
docker compose down -v
```
