# 02: Drilldown Lateral em Modalidades de Escala com Status Operacional do Dia

**What to build:**
Permitir que o gestor inspecione imediatamente quais colaboradores estão associados a uma modalidade de escala (ex: 5x2, 6x1, 12x36) ao clicar nos cards de turnos ou nas fatias do gráfico de distribuição de jornadas na Dashboard (`/dashboard`) e no Organizador de Escalas (`/escalas`). O clique aciona a abertura instantânea de um Drawer lateral deslizante (Sheet), sem reload ou navegação de página. O Drawer apresenta cabeçalho com contagem total de alocados, campo de busca rápida por nome/matrícula, lista com avatar, cargo, departamento, jornada contratual e tag do status de hoje (`Trabalhando Hoje`, `Folga Escalar / DSR`, `Férias` ou `Afastamento/Atestado`), com botão no rodapé para "Gerenciar no Cadastro de Colaboradores".

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Endpoint `/api/escalas/colaboradores?modalidade={tipo}` retornando lista filtrada com dados contratuais e status diário em tempo real.
- [ ] Componente Drawer lateral (Sheet) deslizante reutilizável (`EscalaModalidadeDrawer.tsx`).
- [ ] Disparo do Drawer ao clicar nos cards de modalidade e no gráfico Donut em `DashboardPage.tsx`.
- [ ] Disparo do Drawer ao clicar nos turnos em `EscalasPage.tsx`.
- [ ] Campo de busca instantânea inline por nome e matrícula dentro do Drawer.
- [ ] Indicador do status do colaborador no dia atual (`Trabalhando`, `Folga`, `Férias`, `Atestado`).
- [ ] Testes automatizados cobrindo a rota de consulta por modalidade e a integridade dos dados retornados.
