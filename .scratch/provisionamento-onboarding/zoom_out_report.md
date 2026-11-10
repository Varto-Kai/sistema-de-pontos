# Goldfish Review Report: Stage 5 Initial Zoom Out Re-Audit

**Target:** `docs/designs/provisionamento-onboarding-solides-multiadmin.md` (`Lines 1-542`)  
**Standards:** `[zoom-out-standard]`  
**ReportFile:** `zoom_out_report.md`  

---

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

---

## Severity Breakdown
- 🔴 **Blocker:** 0
- 🟡 **Major:** 2
- 🟢 **Nit:** 3
- **Total Findings:** 5

---

## Status of Previously Identified Issues

| Previous Finding | Previous Severity | Current Status | Resolution Details |
| :--- | :--- | :--- | :--- |
| **1. Incoerência na Máquina de Estados de Governança** | 🔴 Blocker | **RESOLVIDO** | O ciclo de vida foi formalmente harmonizado entre o CUJ 1 (Linhas 60-65), o diagrama de estados da Seção 4 (Linhas 247-255) e o plano de implementação (Linha 398). Os estados agora seguem uma progressão limpa: `ZERO_STATE` $\rightarrow$ `BOOTSTRAP` $\rightarrow$ `DEV_ACTIVE` $\rightarrow$ `FULLY_GOVERNED` (atingido quando $N \ge 2$ administradores corporativos de RH concluem a ativação) $\rightarrow$ `DECOMMISSIONED` (descomissionamento seguro da conta de setup). |
| **2. Limiar da Trava Multi-Admin & Projeção** | 🔴 Blocker / 🟡 Major | **RESOLVIDO** | A validação foi convertida em uma invariante matemática determinística baseada na projeção pós-operação: `(total_admins_ativos - 1) < 2` (Linhas 36, 98, 268-284, 300-301, 398). Eliminaram-se flags frágeis em runtime sujeitas a condições de corrida. |
| **3. Conflito de Domínio Trabalhista (Conta Setup vs. Colaborador)** | 🟡 Major | **RESOLVIDO** | Eliminou-se a obrigação de rebaixar a conta técnica de Day-0 para o perfil `colaborador` (Linhas 11, 32, 65, 258-261, 310). A conta de setup do desenvolvedor permanece desvinculada de `colaborador_id` (`NULL`) e é inativada de forma segura (`ativo = 0`), preservando a pureza fiscal do REP-P (Portaria 671) sem identidades órfãs no PTRP, espelhos ou AFD/AEJ. |
| **4. Resiliência de Parser e Encodings do Solides Ponto** | 🟡 Major | **RESOLVIDO** | O motor de migração (`migracao.py`) agora especifica suporte a múltiplos encodings (`utf-8-sig`, `utf-8`, `cp1252`, `iso-8859-1`), normalização robusta por dicionário de sinônimos de colunas (Linhas 229-239, 403-408), higienização de CPF via Módulo 11 da Receita Federal e política de transação por lote com isolamento de inconsistências estruturadas `{ linha, motivo }`. |
| **5. TTL Diferenciado e Risco de Throttling no Disparo em Massa** | 🟡 Major | **RESOLVIDO** | Foi estabelecida a diferenciação de validade dos tokens (Linhas 11, 33, 76, 393, 493): 24h para perfis `admin` e 7 dias para `colaborador`. Adicionou-se o endpoint de auto-serviço `POST /api/auth/invites/resend-self` (Linhas 83, 294, 396, 427, 464) e controle de vazão SMTP com throttling fixado em 25 e-mails/segundo (Linhas 343, 367, 409, 415). |
| **6. Mecanismo de Emergência Break-Glass** | 🟢 Nit | **RESOLVIDO** | Incluído o utilitário CLI de host local `tools/break_glass_admin.py` (Linhas 99, 320, 450-454, 515) com auditoria compulsória em `auditoria_lgpd`. |
| **7. Deduplicação de Índice SQL em `token_hash`** | 🟢 Nit | **RESOLVIDO** | Removido o `CREATE INDEX idx_convites_token_hash` redundante, preservando a restrição `UNIQUE` nativa (Linha 170). |

---

## Prioritized Findings (Blockers -> Major -> Nits)

### 1. Ausência de Dependência Externa para Suporte a Arquivos XLSX em `requirements.txt` - Severity: Major
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** `Lines 299, 438, 480` e `backend/requirements.txt`
* **Discrepancy Description**: O design especifica suporte no frontend e backend para upload de planilhas nos formatos CSV e XLSX (`POST /api/admin/migracao/solides` multipart CSV / XLSX). Contudo, o arquivo `requirements.txt` do projeto possui apenas as dependências mínimas do monólito (`fastapi`, `uvicorn`, `pydantic`, `sqlalchemy`, `psycopg2-binary`, `pytest`, `httpx`, `pyjwt`, `python-dotenv`). A biblioteca padrão do Python manipula nativamente arquivos CSV, mas **não possui suporte embutido para decodificar arquivos binários Excel (`.xlsx`)**. O plano de implementação detalhado não lista a inclusão de uma biblioteca de parsing de planilhas (como `openpyxl`) em `requirements.txt`.
* **Rationale & Recommendation**: 
  - Adicionar formalmente `openpyxl>=3.1.2` aos itens do Detailed Implementation Plan (modificando `requirements.txt`), ou
  - Restringir explicitamente o escopo inicial de migração do Solides Ponto a arquivos `.csv` (delimitados por vírgula ou ponto-e-vírgula com detecção de encodings), postergando arquivos binários `.xlsx` para uma etapa subsequente para manter a base enxuta e performática.

---

### 2. Blind Response e Cooldown de Reenvio no Auto-Serviço Público (`resend-self`) - Severity: Major
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** `Lines 83, 294, 339, 396, 427` (CUJ 3, Seção 6, NFR 1, Detailed Implementation Plan 4 e 8)
* **Discrepancy Description**: O endpoint `POST /api/auth/invites/resend-self` é de acesso público e recebe exclusivamente `{ "email": "..." }`. Embora a Seção Non-Functional Requirements preveja um rate limit genérico em memória por IP (máximo de 5 tentativas consecutivas), a ausência de uma **resposta uniforme opaca (blind response)** e de um **cooldown por destinatário** introduz duas vulnerabilidades:
  1. *Enumeração de E-mails Corporativos:* Se a API responder com status de erro específico (ex: HTTP 404 para e-mail não cadastrado vs. HTTP 200 para convite renovado), um atacante externo pode mapear a base de colaboradores da empresa.
  2. *E-mail Bombing / Denegamento de Caixa Postal:* Caso um agente rotacione endereços IP, ele pode disparar requisições sucessivas contra o e-mail de um colaborador ou gestor específico, inundando sua caixa postal e prejudicando a reputação do domínio emissor nos filtros de spam.
* **Rationale & Recommendation**:
  - Padronizar a resposta do endpoint para retornar invariavelmente `200 OK` com payload genérico (*"Se houver um convite elegível para este endereço, um novo link foi encaminhado"*), impedindo enumeração cadastral.
  - Adicionar trava de cooldown por destinatário: o backend deve rejeitar (ou silenciar) solicitações de reenvio para o mesmo e-mail caso um convite já tenha sido emitido há menos de 15 minutos (`ultimo_envio_em > NOW() - 15m`).

---

### 3. Validação da Trava Multi-Admin sobre Administradores Já Inativos - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** `Lines 268-285` (Seção 5 - Invariante Matemática)
* **Discrepancy Description**: Na função `validar_restricao_multi_admin`, a lógica executa a projeção `(total_admins_ativos - 1) < 2` sempre que `inativando=True`. Se for executada uma chamada de inativação para um usuário administrador que **já se encontra inativo** (`ativo == 0`), a subtração fictícia `(total_admins_ativos - 1)` reduzirá indevidamente o contador de admins ativos. Se houver exatamente 2 admins ativos e 1 admin previamente inativo, uma chamada idempotente para inativar o admin inativo disparará `MultiAdminViolationError` de forma incorreta.
* **Rationale & Recommendation**: Incluir na guarda inicial da função a verificação do estado ativo atual do usuário:
  ```python
  if not usuario_alvo or usuario_alvo["role"] != "admin" or not usuario_alvo.get("ativo", 1):
      return
  ```

---

### 4. Truncamento das Novas Tabelas no Utilitário de Higienização `reset_ambiente.py` - Severity: Nit
* **Reviewer Lens:** `egm-zoom-out`
* **Affected Scope:** `Lines 528-533` (Verification Plan 2) e `reset_ambiente.py`
* **Discrepancy Description**: O script `reset_ambiente.py` existente na raiz possui uma lista estática de tabelas e não contempla as novas entidades `convites_usuario` e `configuracoes_sistema`. Se essas tabelas não forem limpas, testes sucessivos poderão deixar resíduos de tokens ou flags de bootstrap.
* **Rationale & Recommendation**: Adicionar `reset_ambiente.py` à lista de arquivos modificados no Detailed Implementation Plan, incluindo `convites_usuario` e `configuracoes_sistema` no array `tabelas_transacionais`.

---

### 5. Guarda para `INITIAL_ADMIN_EMAIL` Ausente ou Vazio no Lifespan - Severity: Nit
* **Reviewer Lens:** `egm-inventive-catalyst`
* **Affected Scope:** `Lines 57, 444-449` (CUJ 1 e Detailed Implementation Plan 10)
* **Discrepancy Description**: Caso o container seja iniciado em um ambiente sem a variável de ambiente configurada (`INITIAL_ADMIN_EMAIL=None` ou string vazia), a rotina tentará gerar um convite inválido ou disparar erro de integridade de banco de dados.
* **Rationale & Recommendation**: Adicionar checagem de presença da variável no lifespan antes de disparar o convite de Day-0.

---

## Conclusão do Re-Audit
A re-auditoria de Zoom Out confirma que **todos os apontamentos críticos anteriores (Blocker e Major) foram satisfatoriamente sanados**. O documento apresenta alta coerência estrutural e modelo conceitual robusto.
