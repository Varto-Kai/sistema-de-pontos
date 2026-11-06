# 08: Exportação Consolidada para Folha de Pagamento com Rubricas Parametrizadas

**What to build:**
Endpoint de exportação de eventos apurados para sistemas de folha de pagamento (`POST /api/folha/exportar`). A exportação deve mapear os minutos apurados no espelho para códigos de rubrica configuráveis por empresa (padrões legais: `001` Horas Normais, `050` HE 50%, `100` HE 100%, `200` Adicional Noturno, `301` Atrasos/Faltas, `400` Banco de Horas). A exportação oficial só deve ser permitida para competências no estado `FECHADO` (retornando apenas prévia não-oficial para competências abertas) e deve recusar a exportação caso existam eventos sem rubricas devidamente parametrizadas.

**Blocked by:** 06: Ciclo de Vida da Competência Mensal, Versões do Espelho e Ajustes do Gestor

**Status:** resolved

- [x] Tabela e modelo de parametrização de rubricas da empresa (`rubricas_folha`: empresa_id, tipo_evento, codigo_rubrica, descricao).
- [x] Endpoint `/api/folha/exportar`: aceita `empresa_id` e `mes_ano`.
- [x] Bloqueio com erro 400 se a competência estiver aberta (permitindo apenas parâmetro `previa=true` sinalizado explicitamente como não-oficial).
- [x] Validação de completude das rubricas: rejeita a exportação oficial se houver tipo de evento apurado sem código de rubrica configurado.
- [x] Payload de saída estruturado por colaborador com matrícula, código de rubrica, valor em horas/minutos decimais e referência da competência.
- [x] Testes automatizados cobrindo geração de folha fechada, bloqueio de competência aberta e recusa de rubrica faltante.

