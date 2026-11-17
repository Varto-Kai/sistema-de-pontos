# 04: Visão Setorial Comparativa de Banco de Horas em Colunas Agrupadas com Drilldown

**What to build:**
Na aba "Banco de Horas" da Dashboard executiva (`/dashboard`), disponibilizar um Gráfico de Colunas Agrupadas (Recharts Grouped Bar Chart) que compara lado a lado as colunas de Crédito de Horas Extras (*Nordic Cyan*) e Débitos de Horas (*Rose/Coral*) por departamento da empresa (ex: Operações, Logística, TI, Atendimento, Comercial), com linha ou indicador de Saldo Líquido Setorial. O gráfico deve responder ao seletor de competência do Ticket 03. Ao clicar sobre a coluna de um departamento específico, a listagem analítica logo abaixo deve filtrar instantaneamente para exibir apenas os colaboradores pertencentes àquele departamento, destacando o saldo individual e o status de compensação.

**Blocked by:** 03: Navegador Retroativo Mês a Mês do Banco de Horas com Modelo Híbrido

**Status:** ready-for-agent

- [ ] Endpoint `/api/banco-horas/setores?mes_ano=YYYY-MM` retornando agregações por departamento: total de créditos, total de débitos, saldo líquido e total de colaboradores.
- [ ] Componente `SectorTimeBankGroupedChart.tsx` utilizando Recharts BarChart com barras duplas agrupadas e cores corporativas do Kairós.
- [ ] Resposta dinâmica às mudanças no seletor de competência mensal/anual.
- [ ] Interação de clique na barra do setor disparando filtro instantâneo na tabela de colaboradores do setor.
- [ ] Exibição de cabeçalho analítico com o Saldo Líquido Setorial consolidado.
- [ ] Testes automatizados cobrindo a agregação setorial da API e o cálculo correto de horas positivas vs negativas.
