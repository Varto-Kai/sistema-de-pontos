---
status: ready-for-agent
---

# Especificação: Gestão de Férias, GED Canônico, Hierarquia Multi-Nível e Relatórios Gerenciais do DP

## Problem Statement

O Departamento Pessoal (DP), as lideranças operacionais e os colaboradores enfrentam quatro grandes gargalos na operação diária de gestão de pessoas e conformidade trabalhista:

1. **Risco de Passivo em Férias e Descontrole de Prazos CLT:** As férias dos colaboradores frequentemente se aproximam do término do período concessivo (12 meses após o período aquisitivo) sem planejamento prévio. A ausência de uma régua escalonada de alerta expõe a empresa ao risco iminente de pagamento em dobro (Art. 137 da CLT) e violação do aviso prévio obrigatório de 30 dias (Art. 135 da CLT). Além disso, não há disparo automatizado e idempotente de notificações para o colaborador e seu gestor imediato, gerando cobranças manuais caóticas.
2. **Desordem no GED e Vulnerabilidade no Tratamento de Atestados:** O repositório de documentos não possui padronização hierárquica atrelada ao organograma, propiciando a criação de pastas avulsas e desestruturadas. Na ponta do colaborador, a interface de "Meus Documentos" não oferece um fluxo unificado e guiado para envio de atestados médicos; pior, arquivos inseridos sem metadados clínicos podem gerar ambiguidade ou risco de abonos indevidos sem a auditoria prévia do RH, contrariando o sigilo médico (LGPD Art. 11 e Resolução CFM 1.658/2002) e os artigos 74 e 84 da Portaria MTP nº 671/2021.
3. **Desalinhamento da Hierarquia de Gestão (Operação vs. Sistema):** O sistema hoje opera com uma relação uninível de liderança baseada em um único campo de gestor ou texto livre de departamento. No mundo real de operações e call centers, existem três níveis claros: o Gerente de Setor (que necessita de visão consolidada de todas as equipes do setor), o Supervisor de Equipe (que deve ter visão restrita estritamente aos seus liderados diretos) e o Master/DP (visão global). Essa ausência de segregação multi-nível impede a delegação segura de aprovações e expõe dados de equipes a terceiros.
4. **Ausência de Relatórios Gerenciais e Analíticos Consolidados:** O DP não dispõe de um hub centralizado para exportar relatórios executivos em formatos corporativos (XLSX com identidade visual e CSV com formatação brasileira). Rotinas essenciais de fechamento — como espelho consolidado da competência, extrato analítico de banco de horas, mapa de desvios/inconsistências de jornada e taxa de absenteísmo com atestados — dependem de consultas manuais fragmentadas.

## Solution

Implementar um pacote coeso e integrado de funcionalidades (FEAT-06 a FEAT-11) cobrindo Férias, GED, Governança Organizacional e Relatórios Gerenciais:

1. **Régua de Urgência & Prazos de Férias (FEAT-06):** Esteira analítica baseada estritamente no marco temporal de `data_limite_concessao`, categorizando períodos em faixas visuais: *Normal* (> 90 dias), *Média Urgência* (61 a 90 dias), *Urgente* (31 a 60 dias) e *Crítico / Dobra CLT* (≤ 30 dias ou vencido). Supressão inteligente de alertas caso o colaborador já possua solicitações ativas ou aprovadas cobrindo todo o saldo de dias.
2. **Notificações Automáticas e Idempotentes por E-mail (FEAT-07):** Rotina diária agendada via adaptador de e-mail (`EmailSenderPort`) que detecta o cruzamento das janelas de 90, 60 e 30 dias e dispara lembretes com link de agendamento (*CTA*) direto para colaborador e gestor imediato, com registro de idempotência em tabela de log para impedir reenvios repetitivos no mesmo marco.
3. **Árvore Canônica Estrutural no GED (FEAT-08):** Organização documental estritamente derivada do organograma (`Unidade/Filial > Setor > Colaborador`), eliminando criação de pastas arbitrárias. Cada colaborador possui subpastas canônicas fixas padronizadas (*Contratos & Termos*, *Atestados Médicos*, *Espelhos de Ponto Assinados*, *Saúde Ocupacional/ASO*, *Outros*) com políticas estritas de retenção e sigilo.
4. **Fluxo Unificado e Compulsório de Auditoria de Atestados (FEAT-09):** Modal dinâmico em "Meus Documentos" que, ao detectar a categoria "Atestado Médico", aciona o formulário do PTRP (datas, CRM, médico, CID opcional LGPD) e despacha o pedido para o agregado `AtestadoAggregate` com status `PENDENTE`. Bloqueio total de abonos automáticos: faltas só são justificadas após homologação formal exclusiva do DP/RH, mantendo o CID e o documento clínico mascarados para gestores operacionais.
5. **Hierarquia Organizacional Multi-Nível e Resolução de Escopo RBAC (FEAT-10 & ADR-008):** Entidades estruturadas para `Unidades`, `Setores` e `Equipes`, com resolução canônica de liderança em `listar_liderados_gestor_sql`. Gerentes de Setor enxergam todas as equipes do setor; Supervisores enxergam apenas sua equipe direta; Master/DP retém escopo irrestrito. Migração suave e retrocompatível das bases existentes.
6. **Hub Centralizado de Relatórios Gerenciais DP em XLSX e CSV (FEAT-11):** Módulo de exportação gerencial com 4 relatórios corporativos consolidados (*Espelho da Competência*, *Extrato de Banco de Horas*, *Desvios e Inconsistências de Coleta*, e *Absenteísmo & Atestados*), filtrados dinamicamente pelo escopo RBAC do emissor, gerando planilhas Excel formatadas no tema *Deep Oceanic* e arquivos CSV compatíveis com o Excel Brasil (`utf-8-sig` com delimitador `;`).

## User Stories

1. As a collaborator, I want to see my vacation balance and concessive deadline in my personal portal, so that I can track how much time I have to take my vacation before it expires.
2. As a collaborator, I want to receive an email notification when my vacation concessive deadline reaches 90, 60, and 30 days remaining, so that I remember to plan my vacation with my supervisor in advance.
3. As a collaborator who already scheduled all my remaining vacation days, I do not want to receive alarming urgency emails at 60 and 30 days, so that I am not stressed by notifications for already solved schedules.
4. As a collaborator in "Meus Documentos", I want an "Enviar Documento" button to upload documents, so that I can send required paperwork to HR directly from my portal.
5. As a collaborator submitting a medical certificate through "Meus Documentos", I want the interface to guide me through entering medical dates, doctor name, and CRM, so that my certificate has all legal data required for absence justification.
6. As a collaborator, I want my medical diagnosis and CID code to remain strictly confidential to HR, so that my supervisor only knows I am away for health reasons without knowing my private clinical details.
7. As a collaborator, I want to see the status of my uploaded medical certificate as "Em Análise pelo RH" until it is approved, so that I know HR is reviewing it before my timesheet absence is excused.
8. As a direct supervisor, I want to receive an email notification when an employee in my team reaches the 90, 60, or 30-day vacation deadline window, so that I can align the vacation schedule without operational disruption.
9. As a direct supervisor, I want my dashboard and pending queue to show only the members of my immediate team, so that I am not overwhelmed by requests from teams I do not supervise.
10. As a direct supervisor, I want to see on my team schedule that an employee is on medical leave, without seeing their doctor's note or medical diagnostic codes, so that team shift planning is maintained while respecting legal privacy.
11. As a sector manager, I want to see a consolidated view of all teams and employees assigned to my sector, so that I have complete operational visibility over all shifts and departments under my command.
12. As a sector manager, I want to filter vacation schedules, pending approvals, and attendance reports across any team within my sector, so that I can balance workload between parallel teams.
13. As a sector manager, I do not want to see or modify data from teams that belong to a different sector, so that cross-department organizational boundaries are preserved.
14. As a DP/HR administrator, I want to see a color-coded urgency ruler on the corporate vacation dashboard (Normal > 90d, Média Urgência 61-90d, Urgente 31-60d, Crítico ≤ 30d), so that I can proactively intervene before double-pay penalties apply.
15. As a DP/HR administrator, I want the vacation notification runner to execute daily in an automated and idempotent way, so that no employee receives duplicate emails for the same milestone.
16. As a DP/HR administrator, I want the company's document repository (GED) to be automatically organized as "Branch > Sector > Employee > Canonical Folders", so that staff cannot create disorganized or arbitrary folder structures.
17. As a DP/HR administrator, I want medical certificates submitted anywhere in the platform to require formal HR approval before excusing any timesheet absence, so that the company complies with Portaria 671 and avoids unauthorized paid absences.
18. As a DP/HR administrator, I want to configure and manage the company's organizational tree (Units, Sectors, Teams) and assign Sector Managers and Team Supervisors, so that system permissions mirror operational reality.
19. As a DP/HR administrator, I want existing employees with legacy text departments to be automatically migrated to a default Unit and Sector without data loss or manual setup, so that the upgrade is seamless.
20. As a DP/HR administrator, I want to export a consolidated monthly Timesheet Report in XLSX and CSV, so that I can audit total work hours, overtime (50% and 100%), night shifts, and absences for the entire company or a specific sector.
21. As a DP/HR administrator, I want to export a consolidated Hour Bank Report with previous balances, monthly credits, monthly debits, and current cumulative balances in XLSX and CSV, so that I can track liabilities before payroll closing.
22. As a DP/HR administrator, I want to export an Inconsistencies and Punch Deviations Report in XLSX and CSV, so that managers can resolve missing punches and broken intervals before fiscal closing.
23. As a DP/HR administrator, I want to export an Absenteeism and Medical Certificate Report in XLSX and CSV, so that company leadership can monitor health trends and absenteeism rates across units and departments.
24. As a DP/HR administrator opening an exported CSV file in Brazilian Microsoft Excel, I want the file to be encoded in UTF-8 with BOM and delimited by semicolons (`;`), so that Portuguese accents and date/number columns open perfectly without manual text wizard conversion.
25. As an auditor or legal compliance officer, I want exported XLSX reports to include corporate headers, generation timestamps, and a SHA-256 integrity hash, so that reports presented in labor court or audits have clear provenance.

## Implementation Decisions

### Modules Built and Modified

- **Organizational Structure & Multi-Level RBAC Module:**
  - New entities for `unidades` (branches/sites), `setores` (departments with assigned `gerente_colaborador_id`), and `equipes` (operational units with assigned `supervisor_colaborador_id` and `setor_id`).
  - Evolution of `colaboradores` with nullable foreign keys (`unidade_id`, `setor_id`, `equipe_id`), keeping legacy `departamento` automatically synchronized.
  - Refactoring of canonical query `listar_liderados_gestor_sql` to dynamically resolve access scope: Admin/DP (global), Sector Manager (all teams in sector), Supervisor (direct team only), Collaborator (self only).
  - Recorded in `ADR-008-hierarquia-organizacional-multi-nivel-escopo-rbac.md`.

- **Vacation Urgency Ruler & Notifications Module:**
  - Expansion of vacation domain (`backend/domains/ferias.py`) to compute urgency bands based on `data_limite_concessao`: Normal (>90d), Média Urgência (61–90d), Urgente (31–60d), Crítico (≤30d / Vencida).
  - Implementation of notification suppression logic: if `saldo_disponivel == 0` (all days covered by active/approved requests), 60d and 30d alerts are silenced.
  - Implementation of idempotent notification dispatch use case `executar_regua_notificacoes_ferias_dominio` using `EmailSenderPort`, backed by `ferias_notificacoes_enviadas` table.
  - New internal/admin endpoint `POST /api/ferias/notificacoes/executar-regua`.

- **Canonical Document Tree (GED) & Medical Certificate Workflow:**
  - Virtualized hierarchical tree structure in `backend/domains/documentos.py` exposing endpoint `GET /api/documentos/arvore` structured as `[Unidade] > [Setor] > [Colaborador] > [Subpastas Canônicas]`.
  - Canonical subfolders: `CONTRATOS`, `ATESTADOS`, `ESPELHOS`, `ASO`, `OUTROS`. User creation of arbitrary root folders is blocked.
  - In `MeusDocumentosPage.tsx`, unified "Enviar Documento" modal with category selector:
    - If `categoria == 'ATESTADO'`: dynamically displays the medical form (start date, end date, hours if same day, doctor name, CRM, optional CID) and sends to `POST /api/atestados` with status `PENDENTE`.
    - If other category: uploads file to `documentos_prontuario` with `status_auditoria = 'PENDENTE_RH'`.
  - Strict medical secrecy: Gestores/Supervisores cannot view CID or medical attachments in API endpoints; only DP/Admin (`admin` / `rh`) has approval power and clinical visibility. Zero automatic abono.

- **DP Consolidated Management Reports Hub:**
  - New domain module `backend/domains/relatorios_gerenciais.py` and router `backend/routers/relatorios.py`.
  - Unified endpoint `GET /api/relatorios/exportar?tipo={tipo}&competencia={mes_ano}&unidade_id={id}&setor_id={id}&formato={xlsx|csv}`.
  - Four standardized reports:
    1. `espelho_consolidado`: Total normal hours, overtime 50%/100%, nocturnal hours, absence hours, DSR balance.
    2. `banco_horas_consolidado`: Prior balance, period credits, period debits, final net balance, expiration status.
    3. `desvios_inconsistencias`: Odd punches, incomplete shifts, broken 11h inter-shift or 1h lunch intervals.
    4. `absenteismo_atestados`: Total scheduled workdays, days lost to justified absences (atestados), days lost to unjustified absences, calculated absenteeism rate percentage per unit/sector.
  - Excel formatting: OpenPyXL-based, styled with corporate Deep Oceanic palette, bold totals, proper column widths, and SHA-256 report verification metadata.
  - CSV formatting: Standard RFC 4180 with semicolon delimiter (`;`) and UTF-8-BOM (`utf-8-sig`) for native opening in Brazilian Excel.
  - New frontend page `RelatoriosGerenciaisPage.tsx` with live filters, preview metrics, and instant one-click download buttons.

### Schema Changes (Dual-Dialect Idempotent DDL)

```sql
-- Organograma Multi-Nível
CREATE TABLE IF NOT EXISTS unidades (
    id {pk_type},
    empresa_id INTEGER NOT NULL DEFAULT 1,
    nome VARCHAR(120) NOT NULL,
    codigo VARCHAR(32) NOT NULL,
    cidade VARCHAR(100),
    estado VARCHAR(2),
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em {timestamp_type} NOT NULL,
    FOREIGN KEY(empresa_id) REFERENCES empresas(id)
);

CREATE TABLE IF NOT EXISTS setores (
    id {pk_type},
    unidade_id INTEGER NOT NULL,
    nome VARCHAR(120) NOT NULL,
    codigo VARCHAR(32) NOT NULL,
    gerente_colaborador_id INTEGER,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em {timestamp_type} NOT NULL,
    FOREIGN KEY(unidade_id) REFERENCES unidades(id) ON DELETE CASCADE,
    FOREIGN KEY(gerente_colaborador_id) REFERENCES colaboradores(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS equipes (
    id {pk_type},
    setor_id INTEGER NOT NULL,
    nome VARCHAR(120) NOT NULL,
    codigo VARCHAR(32) NOT NULL,
    supervisor_colaborador_id INTEGER,
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em {timestamp_type} NOT NULL,
    FOREIGN KEY(setor_id) REFERENCES setores(id) ON DELETE CASCADE,
    FOREIGN KEY(supervisor_colaborador_id) REFERENCES colaboradores(id) ON DELETE SET NULL
);

-- Log de Notificações de Férias Idempotente
CREATE TABLE IF NOT EXISTS ferias_notificacoes_enviadas (
    id {pk_type},
    colaborador_id INTEGER NOT NULL,
    periodo_aquisitivo_id INTEGER NOT NULL,
    marco_dias INTEGER NOT NULL, -- 90, 60, 30
    destinatario_tipo VARCHAR(20) NOT NULL, -- 'COLABORADOR', 'GESTOR'
    destinatario_email VARCHAR(150) NOT NULL,
    enviado_em {timestamp_type} NOT NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
    FOREIGN KEY(periodo_aquisitivo_id) REFERENCES periodos_aquisitivos(id) ON DELETE CASCADE,
    CONSTRAINT uq_notif_marco UNIQUE(periodo_aquisitivo_id, marco_dias, destinatario_tipo)
);
```

## Testing Decisions

### What Makes a Good Test

1. **Test External Behavior, Never Internal Machinery:** Tests must invoke HTTP endpoints via `TestClient` or high-level domain functions with real role-authenticated tokens, verifying external contract responses, database state transitions, and audit records.
2. **Deterministic Time and Mocking:** Date calculations for the 90d, 60d, and 30d vacation ruler must be tested with explicit reference dates (`ref_date`). The `EmailSenderPort` must record dispatched messages in memory for assertion without real network sockets.
3. **Dual Dialect Integrity:** Tests must execute cleanly against in-memory SQLite during `pytest` runs and be fully compatible with PostgreSQL 16 schema syntax.
4. **Clean State Guarantee:** Every test suite must leave the database pristine or run in an isolated transactional fixture; running `python reset_ambiente.py` after test runs restores the base demo environment.

### Modules Tested and Test Suites

- `tests/test_ferias_regua.py`:
  - `test_classificacao_urgencia_ferias`: Validates correct band assignment (Normal, 60d, 30d, Vencida) given varying remaining days to `data_limite_concessao`.
  - `test_supressao_notificacao_quando_saldo_zerado`: Validates that periods with `saldo_disponivel == 0` are suppressed from urgent email dispatch.
  - `test_disparo_notificacoes_ferias_idempotencia`: Validates that running the daily vacation ruler triggers exactly one email per milestone (90, 60, 30) for collaborator and supervisor, and subsequent executions on the same day do not duplicate emails.

- `tests/test_hierarquia_rbac.py`:
  - `test_gerente_setor_enxerga_todas_equipes_do_setor`: Validates that a Sector Manager's query returns all collaborators in all teams within that sector.
  - `test_supervisor_enxerga_apenas_equipe_direta`: Validates that a Team Supervisor's query strictly returns members of their own team.
  - `test_admin_dp_enxerga_escopo_global`: Validates that an Admin/DP user sees all units, sectors, and teams.
  - `test_migracao_legada_atribui_unidade_e_setor_padrao`: Validates that legacy employees without unit/team FKs are safely bound to Matriz and default sector without breaking queries.

- `tests/test_ged_arvore_e_atestados.py`:
  - `test_arvore_canonica_estrutura_correta`: Validates `GET /api/documentos/arvore` returns canonical structure `Unidade > Setor > Colaborador > Subpastas`.
  - `test_upload_atestado_meus_documentos_cria_pendencia_ptrp`: Validates uploading medical certificate from "Meus Documentos" enters PTRP queue with status `PENDENTE`.
  - `test_gestor_nao_acessa_cid_nem_anexo_medico`: Validates LGPD Art. 11 masking for supervisor role on medical endpoints.
  - `test_aprovacao_atestado_restrita_ao_dp`: Validates that supervisor cannot execute `POST /api/atestados/{id}/decidir`, and only `admin`/`rh` can approve and excuse absences.

- `tests/test_relatorios_exportacao.py`:
  - `test_exportar_espelho_consolidado_xlsx_e_csv`: Validates status 200, valid XLSX binary stream with OpenPyXL formatting, and CSV with UTF-8-BOM and semicolon delimiter.
  - `test_exportar_banco_horas_consolidado`: Validates balance calculation across employees in the export output.
  - `test_exportar_desvios_e_absenteismo`: Validates consistency metrics and absenteeism rate percentages.
  - `test_relatorio_respeita_escopo_rbac_solicitante`: Validates that a Sector Manager exporting the report only receives rows from their sector.

### Testing Seams Proposed

- **Primary Seam (Highest Level):** REST API / HTTP Seam via FastAPI `TestClient(app)` using scoped authentication cookies/headers for `admin`, `gerente_setor`, `supervisor_equipe`, and `colaborador`.
- **Secondary Seam:** Domain Use Cases Seam for binary generation (`gerar_relatorio_gerencial_xlsx` / `csv`) and time-shifted vacation ruler evaluation (`executar_regua_notificacoes_ferias_dominio(ref_date=...)`).

### Prior Art in Codebase

- `tests/test_ferias.py`: Existing tests for CLT Articles 129–145 vacation fractional periods, holiday blocks, and abono pecuniário.
- `tests/test_atestados.py`: Existing tests for PTRP atestado uploads, CFD/CRM validation, and LGPD logging.
- `tests/test_documentos.py`: Existing tests for GED storage custody and directory traversal prevention.
- `tests/test_extrato_espelho.py`: Existing tests for single-employee XLSX and CSV timesheet generation.

## Out of Scope

1. **Envio de Notificações por WhatsApp ou SMS:** A esteira de lembretes é estritamente via e-mail corporativo (`EmailSenderPort`) e badges visuais na plataforma. Mensageria instantânea externa está fora de escopo.
2. **Assinatura Digital com Certificado A1/A3 (ICP-Brasil):** O sistema utiliza a assinatura eletrônica avançada (Lei 14.063/2020 e Portaria 671) com hash SHA-256 e credenciais auditadas, sem necessidade de tokens físicos de hardware ICP-Brasil.
3. **Criação de Estruturas Matriciais Arbitrárias de N Níveis:** A hierarquia é canônica em 3 níveis operacionais (`Unidade > Setor > Equipe`). Estruturas com profundidade infinita ou matrizes de múltiplos gestores simultâneos para a mesma equipe estão fora de escopo.
4. **Módulo de Folha de Pagamento Contábil Completo:** O sistema gera os relatórios gerenciais e fiscais (AFD/AEJ/XLSX), mas o processamento de holerite líquido, encargos do INSS/FGTS e DIRF permanece nos sistemas ERP contábeis externos da empresa.

## Further Notes

- **Conformidade Inviolável:** Nenhuma das regras de urgência de férias ou validação de documentos interfere no coletor `REP-P`. O princípio da Coleta Livre e Irrestrita (Art. 74 e 80 da Portaria 671) permanece absoluto.
- **Transição Segura:** Todas as migrações DDL em `backend/database.py` utilizam verificação defensiva `IF NOT EXISTS` e blocos de inspeção `try/except` para colunas adicionadas, assegurando que o script de reinício ou testes nunca corrompa dados existentes.
