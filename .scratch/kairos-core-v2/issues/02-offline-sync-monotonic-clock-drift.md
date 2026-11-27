# 02: Registro Offline, Marcador Monotônico e Detecção de Clock Drift

**What to build:**
Mecanismo de sincronização de batidas capturadas offline (`POST /api/ponto/sincronizar` ou payload com `indicador_conexao = "1"`). O servidor deve persistir a data/hora original capturada pelo dispositivo juntamente com seu marcador monotônico (`monotonic_ts`), atribuir NSR consecutivo no momento da gravação no servidor, identificar o canal como offline, calcular o desvio do relógio do dispositivo em relação ao horário do servidor NTP e, caso exceda o limite parametrizado (padrão de 5 minutos), sinalizar a marcação com o alerta `DESVIO_RELOGIO_DETECTADO` registrando o desvio como evidência sem descartar a batida, e emitir o comprovante definitivo.

**Blocked by:** 01: Atomocidade de NSR, Idempotência e Remoção de Restrições Indevidas no REP-P

**Status:** resolved

- [x] Suporte no esquema de `marcacoes` para `indicador_conexao` ('0' online, '1' offline sincronizado) e `marcador_monotonico` (timestamp monotônico ou contador local do dispositivo).
- [x] Endpoint ou suporte no registro aceitando lista de marcações offline a serem sincronizadas em lote ou individualmente com preservação integral da `data_hora_marcacao` original informada pelo dispositivo.
- [x] Cálculo de divergência de relógio: diferença absoluta entre a data/hora do dispositivo e o horário do servidor no momento do envio. Se $> 5$ minutos, atribuir `alerta_auditoria = 'DESVIO_RELOGIO_DETECTADO'` e salvar o desvio em minutos na evidência.
- [x] Marcação gravada preservando todos os campos e gerando comprovante definitivo com NSR e hash encadeado.
- [x] Testes automatizados cobrindo a sincronização em ordem, preservação do carimbo original e registro do alerta de desvio de relógio.

## Resolução e Evidências
- Implementado suporte para `marcador_monotonico TEXT` em `backend/database.py` na tabela `marcacoes` com migração automática via `init_db()`.
- Implementado endpoint `POST /api/ponto/sincronizar` em `backend/main.py` aceitando `SincronizarPontosRequest(batidas=...)` ou lista direta de `RegistroPontoRequest`.
- Centralizada a lógica de gravação atômica em `_gravar_ponto_core`, que preserva o `data_hora_marcacao` original do dispositivo, define `indicador_conexao = "1"`, calcula NSR e Hash SHA-256 encadeado oficiais conforme Portaria 671, e detecta divergência de relógio (`DESVIO_RELOGIO_DETECTADO ({min} min)`).
- Atualizado `POST /api/ponto/registrar` para também aceitar marcações pontuais offline com indicador '1', marcador monotônico e detecção de drift.
- Criada suíte de testes completa em `tests/test_ticket_02_offline_sync.py` seguindo TDD (Fase RED confirmada e Fase GREEN com 6/6 testes aprovados).


