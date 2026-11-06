# Kairós — Sistema de Ponto Eletrônico e Gestão de RH

O **Kairós** é um sistema completo e corporativo para **registro de ponto dos colaboradores (REP-P)** e **tratamento e fechamento de horas pelo RH (PTRP)**. Ele calcula automaticamente horas trabalhadas, tolerâncias CLT (Art. 58), intervalos intrajornada (Art. 71), adicional noturno e hora ficta (Art. 73), horas extras (50%/100%) e banco de horas, além de emitir comprovantes digitais e relatórios com validade fiscal estrita (Portaria MTP nº 671/2021 e LGPD).

---

## 1. Arquitetura do Sistema

O projeto adota uma arquitetura de **Monólito Modular** com **Clean Architecture Concêntrica** e inversão de dependência (DIP):

- **Backend & Runtime:** Python 3.12+ com **FastAPI** e **Uvicorn**, motores de domínio puros (`CalculationEngine`, `SecurityEngine`, `Portaria671AFD`), contratos Pydantic v2 e persistência transacional ACID com **SQLAlchemy 2.0** (PostgreSQL 18 em produção / SQLite local com fallback).
- **Frontend Moderno:** **Vite 6** + **React 19** + **TypeScript** + **Tailwind CSS v4** organizado em arquitetura baseada em features (`frontend/src/features/{ponto, ptrp, espelho, admin}`), com **TanStack Query v5** (cache de API), **Zustand** (estado local/offline), **React Router v7** e Design System exclusivo com suporte nativo a **Modo Claro e Modo Escuro** (fontes `Syne`, `Plus Jakarta Sans`, `Chivo` e `DM Mono`).
- **Conformidade Fiscal:** Geração de arquivos AFD (Tipos 1, 7 e 9) e AEJ, cadeia ininterrupta de hashes criptográficos **SHA-256** e Número Sequencial de Registro (**NSR**) sem lacunas.

---

## 2. Como iniciar o sistema

### A. Backend (API FastAPI)
1. Certifique-se de ter o **Python 3** instalado.
2. No terminal (ou dando dois cliques em `run.bat`):
   ```bash
   pip install fastapi uvicorn pydantic pyjwt sqlalchemy psycopg2-binary pytest httpx
   python run.py
   ```
   *A API estará ativa em:* `http://localhost:8000`

### B. Frontend (Vite + React)
1. Certifique-se de ter o **Node.js** instalado (v20+ recomendada).
2. Na pasta `frontend/`:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   *O frontend de desenvolvimento estará acessível em:* `http://localhost:5173` (com proxy automático para a API FastAPI em `http://localhost:8000`).

3. Para gerar o build de produção:
   ```bash
   cd frontend
   npm run build
   ```
   *Os arquivos estáticos otimizados serão compilados para `frontend/dist`.*

---

## 3. Contas prontas para teste

Na tela inicial de login, você pode utilizar os perfis pré-configurados:

| Perfil | E-mail | Senha | O que este perfil faz? |
| :--- | :--- | :--- | :--- |
| **Colaborador (Horário Comercial)** | `colaborador@tangerino.com.br` | `colab123` | Registra ponto (Entrada, Intervalos, Saída), consulta saldo de horas, audita o espelho do mês e solicita ajustes/abonos. |
| **Colaborador (Plantonista Noturno)** | `carlos@tangerino.com.br` | `carlos123` | Aceite do termo biométrico LGPD e jornada 12x36 atravessando a madrugada com hora ficta noturna (Art. 73 CLT). |
| **Gestora de RH** | `gestor@tangerino.com.br` | `gestor123` | Painel de equipe em tempo real, aprovação ou recusa de pedidos de ajuste de ponto e atestados médicos (com sigilo de CID). |
| **Administrador / Auditor** | `admin@tangerino.com.br` | `admin123` | Fechamento e reabertura de competências mensais, auditoria criptográfica da cadeia SHA-256 e download de arquivos fiscais (AFD/AEJ e folha de pagamento). |

---

## 4. Roteiro prático de testes (5 minutos)

O banco de dados pode ser resetado para o estado limpo de fábrica a qualquer momento executando `python reset_ambiente.py`:

1. **Alterne entre Modo Claro e Modo Escuro:**
   - No topo da aplicação (ícone de **Sol / Lua**), clique para alternar o tema com transição suave.
2. **Bata o 1º Ponto do Sistema (Como Colaborador):**
   - Acesse a rota `/` (Registrador REP-P).
   - Registre o ponto e acompanhe a geração instantânea do **Comprovante Oficial** com o **NSR** sequencial e o **Hash SHA-256**.
3. **Solicite e Aprove Ajustes no Painel PTRP:**
   - Acesse o **Painel do Gestor** (`/ptrp`) para visualizar métricas da equipe, status de presença e solicitações de ajuste pendentes de homologação.
4. **Espelho de Ponto e Banco de Horas:**
   - Acesse `/espelho` para inspecionar a grade diária de batidas, saldos de horas trabalhadas e assinatura eletrônica mensal.
5. **Auditoria Criptográfica e Exportações Fiscais:**
   - Acesse `/admin` para rodar a auditoria do encadeamento SHA-256 e testar a emissão de relatórios fiscais oficiais (AFD e AEJ).

---

## 5. Higiene e Reset do Ambiente

Para restaurar o banco de dados local para o estado **PRISTINE** (zerando batidas de teste e preservando os cadastros e usuários base):

```bash
python reset_ambiente.py
```


---

## 6. Para quem vai contribuir com código

Todo commit precisa citar uma issue do GitHub (ex.: `closes #52`). Ative a verificação automática uma vez no seu clone:

```bash
git config core.hooksPath .githooks
```
