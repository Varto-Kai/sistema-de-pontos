# Kairós (Tangerino Core) — Sistema de Ponto Eletrônico & Compliance Fiscal (Portaria MTP nº 671/2021)

Sistema completo de **Registro Eletrônico de Ponto via Programa (REP-P)** e **Programa de Tratamento de Registro de Ponto (PTRP)**, construído em conformidade estrita com a **Portaria MTP nº 671/2021**, **CLT** e **LGPD (Lei nº 13.709/2018)**.

Este pacote encontra-se em **Estado Limpo de Fábrica (*Pristine Test State*)**: todas as tabelas de marcações, espelhos, ajustes e logs estão zeradas para que você e sua equipe possam alimentar batidas de ponto, testar cercas geográficas, aprovar ocorrências, assinar espelhos e exportar arquivos fiscais (`AFD`, `AEJ` e Folha) a partir do **NSR #1**.

---

## ⚡ Instalação e Execução Rápida

### 1. Instalar Dependências (Python 3.10+)
No terminal, dentro da pasta raiz do projeto, instale os pacotes necessários:
```bash
pip install fastapi uvicorn pydantic pyjwt
```

### 2. Iniciar o Servidor
Você pode iniciar o sistema com **duplo clique** (Windows) ou via **linha de comando**:

**Opção A — 1 Clique no Windows:**
```cmd
run.bat
```

**Opção B — Terminal:**
```bash
python run.py
```
O servidor iniciará em **`http://localhost:8000`** e abrirá automaticamente no seu navegador padrão.
*(Para simular o Crachá Mobile / App do Colaborador, acesse também `http://localhost:8000/mobile-card.html`)*

---

## 🔑 Credenciais de Acesso (RBAC & Perfis de Teste)

O banco de dados inicial (`pontos.db`) já vem configurado com **1 empresa sede** (Av. Paulista, 1000) e **4 contas de acesso** distribuídas entre os perfis de permissão:

| Perfil (Role) | Usuário / Nome | E-mail de Login | Senha | Escala / Características |
| :--- | :--- | :--- | :--- | :--- |
| **Colaborador** | Victor Lacerda | `colaborador@tangerino.com.br` | `colab123` | Escala `5x2` (08:00 às 17:00) • Banco de Horas Ativo |
| **Colaborador** | Carlos Eduardo Rocha | `carlos@tangerino.com.br` | `carlos123` | Escala `12x36` Noturna (19:00 às 07:00) • Exibe Modal LGPD no 1º login |
| **Gestor (RH / DP)** | Mariana Costa | `gestor@tangerino.com.br` | `gestor123` | Escala `5x2` (09:00 às 18:00) • Aprova ajustes, abonos e fecha competências |
| **Administrador** | Super Admin / Auditor | `admin@tangerino.com.br` | `admin123` | Acesso irrestrito a Auditoria Fiscal, AFD, AEJ, LGPD e Cadastros |

> **Nota sobre Registro de Ponto:** Ao bater o ponto pela interface web ou mobile, informe a senha do colaborador logado (ex: `colab123`) para assinatura de não-repúdio do comprovante fiscal.

---

## 🔄 Como Resetar o Ambiente a Qualquer Momento

Deseja limpar todas as batidas de teste e voltar o banco de dados ao **estado zero de fábrica** (próxima batida = **NSR #1**)? Basta executar:

```bash
python reset_ambiente.py
```

O utilitário apaga todas as marcações, ajustes, espelhos mensais, fechamentos de competência e logs de auditoria, zera o saldo inicial de banco de horas e compacta o arquivo `pontos.db` mantendo apenas os cadastros base acima.

*(Opcional: caso queira popular o banco com dezenas de batidas simuladas prontas para demonstração imediata de relatórios, execute `python -m backend.seed_data`).*

---

## 🌟 Principais Módulos e Conformidades Implementadas

### 1. Coleta REP-P & Imutabilidade Criptográfica (Portaria 671)
- **Encadeamento SHA-256 (Ledger Imutável):** Cada marcação gera um hash SHA-256 encadeado com o hash do NSR anterior, impedindo adulteração ou exclusão retroativa.
- **Sincronização Offline & Detecção de Fraude de Relógio:** Suporte a batidas offline com carimbo original (`data_hora_marcacao`) versus carimbo do servidor (`data_hora_gravacao`), sinalizando desvios de relógio (`DESVIO_RELOGIO_DETECTADO`).
- **Geofencing Haversine:** Cálculo de distância em metros até a sede com alerta automático de batida fora do raio (`FORA_GEOFENCE`).
- **Comprovante Fiscal de Registro de Ponto:** Emissão instantânea com NSR sequencial e assinatura digital verificável.

### 2. Motor de Apuração CLT & Tratamento de Ponto (PTRP)
- **Tolerância Legal (Art. 58 § 1º CLT):** Desconsideração automática de variações de até 5 min por marcação (limite de 10 min diários).
- **Horas Extras & Escalas (5x2, 6x1, 12x36):** Cálculo automático de HE 50% (dias úteis) e HE 100% (domingos, feriados e folgas).
- **Adicional Noturno & Hora Ficta Reduzida (Art. 73 CLT):** Conversão automática do período entre 22:00 e 05:00 com fator de `52m30s` (`60 / 52.5`) e prorrogação noturna.
- **Workflow de Ajustes e Abonos:** Solicitação de inclusão de ponto esquecido, desconsideração de marcação duplicada e abono por atestado médico (Art. 473 CLT) com aprovação hierárquica e bloqueio de autoaprovação.

### 3. Governança, Fechamento e Exportação Fiscal
- **Ciclo de Competências Mensais:** Bloqueio de retroatividade em competências fechadas e versionamento em caso de reabertura justificada.
- **Espelho de Ponto Eletrônico:** Conferência diária detalhada com assinatura eletrônica do colaborador e hash de integridade.
- **Exportações Fiscais Oficiais:**
  - **AFD (Arquivo Fonte de Dados):** Layout posicional oficial (Registros Tipo 1, Tipo 7 e Trailer Tipo 9) com verificador de cadeia SHA-256 em tempo real.
  - **AEJ (Arquivo Eletrônico de Jornada):** Exportação estruturada do tratamento de ponto.
  - **Integração com Folha de Pagamento (CSV/JSON):** Consolidação por rubricas (`001` Horas Normais, `050` HE 50%, `100` HE 100%, `200` Adic. Noturno, `301` Atrasos, `302` Faltas, `400` Banco de Horas).
- **Conformidade LGPD:** Termo de consentimento com registro de aceite, relatório de portabilidade dos dados do titular (Art. 18 LGPD) e trilha de auditoria de acessos.

---

## 📁 Estrutura de Diretórios
- `backend/`
  - `main.py` — API REST FastAPI, RBAC, endpoints de ponto, tratamento, fechamento e exportações.
  - `database.py` — Schema SQLite (`pontos.db`) e cadastros estruturais iniciais.
  - `calculation_engine.py` — Motor de cálculo trabalhista (CLT Art. 58, 71, 73, escalas e banco de horas).
  - `portaria671.py` — Gerador posicional do AFD/AEJ e motor de encadeamento SHA-256.
  - `security.py` — Autenticação JWT, PBKDF2-HMAC-SHA256 e controle de acesso por perfil.
- `frontend/`
  - `index.html` & `app.js` — Interface operacional completa (Terminal REP-P, Espelho, Tratamento, Folha e Auditoria).
  - `mobile-card.html` — Simulador de Crachá Digital / Coletor Mobile com suporte a fila offline.
- `reset_ambiente.py` — Utilitário de limpeza completa para retorno ao estado de fábrica.
- `run.py` / `run.bat` — Inicializadores rápidos do servidor.
