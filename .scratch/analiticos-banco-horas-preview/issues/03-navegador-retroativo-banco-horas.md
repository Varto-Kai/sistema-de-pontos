# 03: Navegador Retroativo Mês a Mês do Banco de Horas com Modelo Híbrido

**What to build:**
Disponibilizar no componente de Banco de Horas e nos resumos da liderança um seletor dropdown mensal/anual que permita ao gestor e ao colaborador auditar o histórico de saldo mês a mês (cobrindo os últimos 12 meses até a competência atual). O painel deve exibir de forma clara e destacada duas métricas essenciais: o Saldo Apurado no Mês Selecionado (Delta da competência: créditos de horas extras vs débitos de atrasos) e a Posição Acumulada no Ciclo no fechamento daquele mês. Para meses com competência já encerrada (`status == 'FECHADO'`), os dados são obtidos do snapshot imutável registrado em `espelho_mensal` (respeitando a imutabilidade da Portaria 671/2021); para a competência em aberto, os valores são calculados dinamicamente via `CalculationEngine`.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Suporte a parâmetro `mes_ano` em `/api/gestor/dashboard-summary` e criação do endpoint `/api/banco-horas/competencia?mes_ano=YYYY-MM`.
- [ ] Implementação da lógica híbrida: snapshot imutável de `espelho_mensal` para competências fechadas e agregação em tempo real via `CalculationEngine` para competência aberta.
- [ ] Cálculo e exposição explícita do Saldo da Competência (Delta mensal) e da Posição Acumulada no Ciclo.
- [ ] Componente seletor dropdown de competências integrado em `TimeBankCard.tsx` e `DashboardPage.tsx`.
- [ ] Atualização reativa dos indicadores e barras de progresso ao trocar de competência.
- [ ] Testes automatizados cobrindo a fidelidade dos saldos para meses fechados vs meses abertos.
