---
status: ready-for-agent
---

# Especificação: Analíticos de Banco de Horas, Desvios de Jornada, Drilldown de Escalas e Preview de Mídias no PTRP

## Problem Statement

Gestores, analistas de Departamento Pessoal (DP) e profissionais de RH encontram gargalos de produtividade, atrito visual e pontos cegos analíticos na rotina diária de apuração de ponto (PTRP) e gestão de jornadas:

1. **Atrito na Esteira de Aprovação de Ajustes e Pendências:** Na Central de Pendências e no painel do gestor, a tomada de decisão para aprovar ou recusar solicitações de ajuste, batidas de ponto anômalas ou inclusões de horários esquecidos exige abrir modais profundos e navegar entre telas apenas para checar uma foto de batida facial ou um comprovante anexado pelo colaborador. Isso desacelera fluxos de alta demanda operacional.
2. **Desconexão entre Indicadores de Escalas e Colaboradores:** Os painéis executivos exibem a contagem de colaboradores distribuídos por modalidade de escala (5x2, 6x1, 12x36), mas não oferecem um caminho ágil para inspecionar imediatamente quem são as pessoas alocadas naquela modalidade sem quebrar o contexto de trabalho navegando para outra página e perdendo os filtros ativos.
3. **Impossibilidade de Auditoria Retroativa do Banco de Horas:** O saldo de banco de horas é apresentado apenas no seu valor consolidado atual. Gestores e DP não conseguem selecionar competências passadas (mês a mês) para verificar qual era a posição fechada de créditos e débitos da equipe em meses anteriores, nem auditar o histórico de evolução sob a CLT.
4. **Falta de Comparabilidade de Passivo entre Setores:** A liderança não possui visão comparativa entre diferentes departamentos da empresa. Gráficos de área genéricos não permitem discernir com rapidez quais setores geram mais horas extras (crédito/passivo) versus quais acumulam horas faltantes (débitos).
5. **Invisibilidade de Riscos Trabalhistas e Desvios de Jornada:** O DP não dispõe de um painel proativo para monitorar precocemente infrações à legislação trabalhista (ex: violação do Art. 59 da CLT por excesso de 2h extras diárias) ou passivos financeiros que expirarão ao fim do ciclo de compensação semestral/anual, dificultando tomadas de decisão preventivas de escala.

## Solution

Implementar um pacote integrado de analíticos avançados de jornada, governança de banco de horas e produtividade no PTRP:

1. **Esteira Ágil de Aprovação com Preview de Mídias e Sigilo LGPD (FEAT-01):** Miniaturas visuais inline (thumbnails 40x40px) renderizadas diretamente na listagem da Central de Pendências (`/pendencias`) e na esteira da PTRP (`/ptrp`). Hover popover flutuante para inspeção rápida e clique para visualização em lightbox de alta resolução. Aplicação estrita de regras de sigilo médico da LGPD (Art. 11), permitindo a visualização de fotos faciais da batida (`foto_base64`) e comprovantes operacionais comuns para gestores, mas mantendo laudos médicos e CIDs restritos exclusivamente a RH e Medicina do Trabalho.
2. **Drilldown Lateral de Escalas de Trabalho (FEAT-02):** Mecanismo interativo ativado por clique nos cards ou fatias gráficas de turnos (5x2, 6x1, 12x36), abrindo um Drawer lateral (Sheet) deslizante in-place com a relação de colaboradores daquela escala, contendo busca instantânea, dados contratuais, horário previsto, status de presença do dia atual e atalho opcional para o cadastro.
3. **Navegador Retroativo Mês a Mês do Banco de Horas (FEAT-03):** Seletor de competência dropdown (últimos 12 meses + competência aberta atual) integrado aos cartões e dashboards. Arquitetura de dados híbrida: meses fechados consomem snapshots auditados do `espelho_mensal` (respeitando a imutabilidade da Portaria 671/2021); o mês corrente é calculado em tempo real via `CalculationEngine`. Apresentação explícita de duas métricas essenciais: o *Saldo do Mês (Delta da Competência)* e o *Saldo Acumulado no Ciclo*.
4. **Visão Setorial Comparativa em Colunas Agrupadas (FEAT-04):** Gráfico de Barras Agrupadas (*Grouped Bar Chart*) na aba "Banco de Horas" do Dashboard executivo, comparando lado a lado as colunas de Crédito de Horas (*Nordic Cyan*) e Débito de Horas (*Rose/Coral*) por departamento, com linha/indicador de saldo líquido. O clique em uma coluna filtra dinamicamente a tabela analítica inferior para exibir apenas os colaboradores daquele setor.
5. **Painel de Desvios de Jornada e Gestão de Passivo para o DP (FEAT-05):** Nova aba analítica de alto nível no `/dashboard` intitulada "Desvios & Passivo Trabalhista", comutável entre "Visão Semanal" e "Visão Mensal". Implementação da **Matriz de Alerta de Passivo Trabalhista** com semáforo de risco CLT:
   - 🔴 **Crítico:** Violação do Art. 59 da CLT (> 2h extras/dia por colaborador) ou saldo acumulado > 40h sem compensação programada.
   - 🟡 **Atenção:** Taxa de débitos e atrasos não justificados > 10% da jornada contratual.
   - 🟢 **Equilibrado:** Cumprimento da escala dentro da tolerância legal de 10 min/dia.

## User Stories

1. As a team manager in the Central de Pendências, I want to see a thumbnail image of the facial punch directly in the table row, so that I can quickly verify who punched in without opening a full-page modal.
2. As a team manager reviewing a timesheet adjustment request, I want to hover over the attachment thumbnail to see an enlarged floating preview of the ticket or receipt, so that I can validate the employee's justification in under two seconds.
3. As a team manager, I want to click on the attachment thumbnail to open a focused lightbox preview with zoom, so that I can inspect fine details on receipts or documents when needed.
4. As an HR administrator, I want medical certificates (atestados) with ICD/CID and clinical data to remain hidden from non-medical managers under LGPD Art. 11, so that sensitive employee health data is never illegally exposed.
5. As an HR administrator or company doctor, I want to view full medical attachments and ICD codes in the approval queue, so that I can properly validate medical leaves and occupational health records.
6. As a team manager in the PTRP leadership summary, I want pending punch adjustments to display visual photo badges indicating whether the punch was facial or manual, so that I understand the collection context immediately.
7. As an operations manager reviewing the executive dashboard, I want to click on the "12x36 Plantão" card or chart slice, so that a lateral drawer slides open showing all employees assigned to that shift without navigating away from the dashboard.
8. As a manager viewing the scale drilldown drawer, I want to see the total number of employees in that scale and their contractual shift hours (e.g., 08:00 to 17:00), so that I know the exact schedule bounds.
9. As a manager in the scale drilldown drawer, I want to see a real-time status tag for each employee today (e.g., Working Today, On Day Off / DSR, On Vacation, On Medical Leave), so that I know the current shift staffing level.
10. As a manager in the scale drilldown drawer, I want a quick search bar to filter employees by name or registration number, so that I can find a specific team member instantly.
11. As an HR manager in the scale drilldown drawer, I want a direct link button to "Gerenciar no Cadastro de Colaboradores", so that I can reassign schedules or edit employee profiles if staffing rebalancing is needed.
12. As a manager tracking team hours, I want a monthly/yearly competence dropdown selector on the Banco de Horas card, so that I can navigate back to previous months (e.g., September 2026) and audit past balances.
13. As a DP analyst, I want the retroactive time bank view to display the exact apurado balance generated in that specific month (monthly delta), so that I can audit monthly payroll additions or deductions.
14. As a DP analyst, I want the retroactive time bank view to also display the cumulative cycle balance at the end of that competence, so that I can track progress toward the 6-month compensation cycle deadline.
15. As a labor auditor inspecting closed months, I want the historical balance numbers to match the immutable snapshot stored in `espelho_mensal` without retroactive shifts, so that legal compliance with Portaria 671/2021 is preserved.
16. As a team manager reviewing the current open month, I want the time bank balance to update dynamically as daily punches are recorded, so that I have an up-to-the-minute view of current team hours.
17. As an executive director viewing the Banco de Horas tab, I want a grouped column chart comparing positive hours (credits/overtime) and negative hours (debts/delays) side by side across company departments, so that I can compare departmental performance.
18. As a director looking at the grouped sector chart, I want credit hours rendered in Nordic Cyan and debit hours in Rose/Coral with a clear Net Balance indicator, so that positive and negative hours are immediately distinguishable.
19. As a director analyzing the grouped sector chart, I want to click on a specific department's column (e.g., "Operações") to filter the employee list below to only show employees from that department, so that I can identify specific team contributors.
20. As a DP manager, I want a dedicated "Desvios & Passivo Trabalhista" tab on the executive dashboard, so that I can monitor compliance risks across all company sectors in one central place.
21. As a DP manager, I want to toggle the Desvios panel between a "Visão Semanal" and a "Visão Mensal", so that I can inspect both short-term operational anomalies and monthly compensation trends.
22. As a DP manager, I want the Desvios panel to highlight departments in Red (Crítico) if average overtime exceeds 2 hours per day per employee, so that we can prevent labor infractions under CLT Art. 59.
23. As a DP manager, I want the Desvios panel to alert me when an employee accumulates more than 40 hours of overtime without scheduled time off, so that the company can schedule compensatory days before incurring costly cash payouts.
24. As a DP manager, I want the Desvios panel to highlight departments in Yellow (Atenção) if unexcused delays and missing hours exceed 10% of planned working hours, so that absenteeism can be addressed.
25. As a collaborator viewing my personal time bank, I want to view my monthly balance history across past competencies, so that I have transparency over how my extra hours and delays were calculated.

## Implementation Decisions

### Modules Built and Modified
- **Central de Pendências & PTRP Frontend (`frontend/src/features/pendencias/` e `frontend/src/features/ptrp/`):** Adição de componentes de miniatura inline (40x40px), popover flutuante para preview no hover e modal Lightbox para visualização completa com zoom.
- **BFF de Pendências e Mídias (`backend/routers/pendencias.py` e `backend/domains/pendencias.py`):** Inclusão de metadados leves de mídia (`tem_anexo`, `tipo_anexo`, `miniatura_url`) na listagem de pendências, com mascaramento de atestados médicos sensíveis para perfis de gestor conforme LGPD Art. 11.
- **Drawer de Modalidades de Escala (`frontend/src/features/escalas/components/EscalaModalidadeDrawer.tsx`):** Componente Sheet lateral deslizante, integrado a cliques nos cards de escala de `DashboardPage.tsx` e `EscalasPage.tsx`, consumindo endpoint de colaboradores por modalidade com status de presença em tempo real.
- **Endpoint de Colaboradores por Modalidade (`backend/routers/escalas.py`):** Consulta filtrada por `escala_tipo` com agregação do status do dia atual (`TRABALHANDO`, `FOLGA`, `FERIAS`, `ATESTADO`).
- **Navegador de Competências de Banco de Horas (`backend/routers/ptrp.py` e `backend/domains/ptrp.py`):** Parâmetro opcional `mes_ano` em `/api/gestor/dashboard-summary` e novo endpoint `/api/banco-horas/competencia` com suporte ao modelo híbrido (snapshot imutável de `espelho_mensal` para meses fechados e `CalculationEngine` em tempo real para meses abertos).
- **Gráfico Agrupado de Banco de Horas por Setor (`frontend/src/features/dashboard/components/SectorTimeBankGroupedChart.tsx`):** Componente Recharts `BarChart` com barras duplas (*Nordic Cyan* para Créditos vs *Rose/Coral* para Débitos) e evento de seleção para drilldown nominal.
- **Endpoint de Agregação Setorial de Horas (`backend/routers/ptrp.py`):** Rota `/api/banco-horas/setores?mes_ano=YYYY-MM` retornando agregações agrupadas por `departamento`.
- **Painel de Desvios de Jornada e Passivo (`frontend/src/features/dashboard/components/DesviosJornadaPanel.tsx`):** Nova aba no `DashboardPage.tsx` com alternância Semanal/Mensal, cards de telemetria de risco CLT, matriz semafórica (🔴 Crítico, 🟡 Atenção, 🟢 Equilibrado) e tabela de setores ordenados por passivo trabalhista.
- **Endpoint de Telemetria de Desvios CLT (`backend/routers/ptrp.py`):** Rota `/api/analiticos/desvios-jornada` avaliando violações do limite de 2h/dia (Art. 59 CLT), horas acumuladas sem compensação (> 40h) e índice de absenteísmo.

### Architectural Decisions (ADR-009 & ADR-006 Compliance)
- **Snapshot Imutável vs Cálculo Dinâmico:** Preserva a integridade fiscal da Portaria 671/2021. Competências fechadas jamais recalculam saldos históricos via SQL volátil; seus totais vêm de `espelho_mensal`.
- **Desacoplamento e Lazy Loading de Mídias:** A API nunca envia Base64 no payload da listagem de pendências. Envia apenas a URL de preview (`/api/marcacoes/{id}/comprovante-visual` ou `/api/atestados/{id}/anexo`), garantindo respostas JSON abaixo de 100KB.
- **Segregação de Sigilo Médico LGPD:** Colaboradores de papel `gestor` recebem `sigilo_medico: true` e `arquivo_id: null` para atestados médicos na Central de Pendências, preservando a intimidade do trabalhador.
- **Preservação de Contexto com Drawers:** Nenhuma interação analítica de drilldown força recarregamento ou redirecionamento de página inteira.

## Testing Decisions

### O que caracteriza um bom teste
- Testar o comportamento observável externamente nos limites do sistema (contratos HTTP da API e interações de usuário), evitando assertar estruturas internas efêmeras ou mocks desnecessários.
- Validar conformidade legal da Portaria 671/2021 (sem bloqueios de coleta ou alterações em dados imutáveis fechados) e da LGPD Art. 11 (mascaramento de CID para gestores).

### Módulos e Seams a serem testados
- **Seam 1: HTTP API / BFF (FastAPI TestClient):**
  - `GET /api/pendencias`: Validação do retorno dos campos `tem_anexo`, `tipo_anexo`, `miniatura_url` e mascaramento de atestados médicos para usuário gestor vs admin.
  - `GET /api/escalas/colaboradores?modalidade=12x36`: Validação do filtro por escala e cômputo correto do status do dia atual.
  - `GET /api/gestor/dashboard-summary?mes_ano=YYYY-MM`: Validação do retorno de saldos para competência fechada vs competência aberta.
  - `GET /api/banco-horas/setores?mes_ano=YYYY-MM`: Validação dos somatórios de crédito, débito e saldo líquido por setor.
  - `GET /api/analiticos/desvios-jornada?periodo=semanal`: Validação da classificação de risco trabalhista CLT (violações > 2h/dia marcadas como CRÍTICO).
- **Seam 2: Frontend Component / Integration:**
  - Renderização das miniaturas inline na Central de Pendências e abertura do Lightbox.
  - Abertura suave do Sheet de escalas ao clicar no card da modalidade.
  - Alteração reativa do seletor de competência atualizando os valores do Banco de Horas.
  - Clique na coluna do setor filtrando a listagem de colaboradores.
  - Comutação entre visão semanal e mensal no painel de desvios.

### Prior Art na base de testes
- `tests/test_pendencias.py` (padrão de testes da Central de Pendências e aprovação em lote).
- `tests/test_ticket_18_etapa1_dashboard_segregacao.py` (testes de perfil e métricas de liderança).
- `tests/test_ticket_21_extrato_espelho_periodo.py` (testes de filtragem de competências e extrato retroativo).
- `tests/test_ticket_30_auditoria_visual_comprovante_digital.py` (testes de comprovante visual e foto de batida).

## Out of Scope

- Edição cadastral em lote de colaboradores dentro do Drawer de escalas (alterações estruturais continuam em `/colaboradores`).
- Algoritmo de inteligência artificial generativa para análise preditiva de desvios futuros de jornada (mantido cálculo analítico determinístico baseado na CLT).
- Upload de novos tipos de arquivo que não sejam imagens (PNG, JPG, WebP) ou PDF nos anexos comprobatórios.
- Pagamento automático pecuniário de banco de horas via integração bancária direta (geração de rubricas continua via exportação fiscal).

## Further Notes

- **Identidade Visual:** Todos os novos componentes devem seguir rigorosamente a estética de Kairós definida em `AGENTS.md` (tipografia unificada em **Manrope**, cartões com bordas suaves `rounded-2xl` e `rounded-3xl`, números em **Fira Code** e suporte nativo ao Modo Claro e Modo Escuro Deep Oceanic Cyan).
- **Ambiente Limpo:** Conforme regra inviolável do repositório, executar `python reset_ambiente.py` após qualquer bateria de testes para manter `pontos.db` higienizado para testes de demonstração.
