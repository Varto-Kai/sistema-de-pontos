# 05: Painel Analítico de Desvios de Jornada e Matriz de Risco Trabalhista para o DP

**What to build:**
Criar uma nova aba de alto nível na Dashboard Executiva (`/dashboard`) intitulada "Desvios & Passivo Trabalhista" para monitoramento proativo de riscos pelo DP e Diretoria. O painel possui um seletor para alternar entre "Visão Semanal" e "Visão Mensal", cartões de telemetria de risco legal (excesso de horas extras Art. 59 CLT e saldo a expirar sem compensação) e uma Matriz de Alerta Setorial com semáforo de criticidade: 🔴 Crítico (média semanal > 2h extras/dia por colaborador ou acúmulo > 40h no ciclo sem previsão de compensação), 🟡 Atenção (índice de faltas/débitos não justificados > 10% da jornada prevista) e 🟢 Equilibrado (jornadas regulares). Inclui tabela de equipes ordenada pelo passivo financeiro estimado e colaboradores em situação de risco de conformidade.

**Blocked by:** 03: Navegador Retroativo Mês a Mês do Banco de Horas com Modelo Híbrido

**Status:** ready-for-agent

- [ ] Endpoint `/api/analiticos/desvios-jornada?periodo=semanal|mensal` calculando indicadores de infração da CLT Art. 59, horas excedentes e taxas de débitos por equipe.
- [ ] Classificação automatizada dos setores em semáforo de risco trabalhista (🔴 Crítico, 🟡 Atenção, 🟢 Equilibrado).
- [ ] Componente `DesviosJornadaPanel.tsx` integrado como 4ª aba oficial em `DashboardPage.tsx`.
- [ ] Toggle de alternância fluida entre Visão Semanal e Visão Mensal.
- [ ] Cartões de KPI com alertas de passivo trabalhista e colaboradores com risco de extrapolação do limite de 2h extras/dia.
- [ ] Tabela analítica de departamentos ordenada por criticidade e horas excedentes acumuladas.
- [ ] Testes automatizados cobrindo os cálculos da régua de risco CLT e validação dos cenários críticos vs regulares.
