# TASK-048: Correção da Atualização da Interface do 1º Ponto Batido (Status-Dia e Chips de Etapas)

Status: ready-for-agent
GitHub Issue: #48

## Descrição
Resolve divergência de contrato entre o backend (`/api/ponto/status-dia/{colaborador_id}`) e o frontend (`atualizarStatusJornadaColaborador`).
O backend retornava `etapas` e `proxima_etapa.indice`, enquanto o frontend buscava `data.historico` e `data.proxima_etapa.ordem`, fazendo com que os chips de jornada permanecessem indefinidamente como 'Pendente' e nunca exibissem o 1º ponto batido com horário e NSR.

## Critérios de Aceite
1. Na carga inicial sem batidas, o chip da 1ª etapa ('etapa-chip-1') deve ser marcado como 'Próxima' com estilo destacado.
2. Ao registrar o 1º ponto (Entrada), o badge atualiza para '1/4 batidas'.
3. O chip 'etapa-chip-1' atualiza imediatamente com o horário da batida e o NSR oficial gerado.
4. O chip 'etapa-chip-2' transiciona para 'Próxima'.
5. O teste E2E automatizado com Playwright (`tests/test_e2e_ponto_interface.py`) passa com 100% de sucesso.
