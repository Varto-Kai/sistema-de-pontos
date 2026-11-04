# 01: Atomocidade de NSR, Idempotência e Remoção de Restrições Indevidas no REP-P

**What to build:**
Adequação do endpoint de registro de ponto (`POST /api/ponto/registrar`) às premissas e exigências legais do REP-P (Art. 79 da Portaria MTP nº 671/2021). O sistema deve garantir atribuição atômica de NSR consecutiva sem lacunas sob concorrência, suportar chave de idempotência (`Idempotency-Key` ou `idempotency_key`) retornando o mesmo comprovante em requisições repetidas sem gerar novo NSR, detectar batidas sucessivas em curto intervalo como "possível duplicidade" para o gestor sem descartá-las, remover bloqueios arbitrários de horário e limites rígidos de batidas diárias no momento do registro, e emitir comprovante imediato contendo hashes SHA-256 encadeados.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Campo `idempotency_key` persistido na tabela `marcacoes`. Se uma requisição com o mesmo `idempotency_key` for recebida, retorna o comprovante existente com HTTP 200 sem gerar novo NSR.
- [x] Atribuição de NSR em transação atômica ou lock sequencial no SQLite, garantindo que requisições concorrentes recebam NSRs estritamente consecutivos sem duplicação nem lacunas.
- [x] Remoção de restrições de bloqueio no registro de ponto: o REP-P não deve rejeitar a batida com erro 400 por limite de batidas diárias nem com erro 422 por horário fora da tolerância (tolerâncias pertencem ao motor de apuração PTRP).
- [x] Batidas do mesmo colaborador efetuadas em sequência curta (ex: menos de 60 segundos) com chaves diferentes são aceitas e marcadas com alerta `POSSIVEL_DUPLICIDADE`.
- [x] Emissão do comprovante de registro de ponto imediato conforme os requisitos da Portaria 671 (NSR, data/hora com fuso, hashes SHA-256 encadeados, dados de empregador e empregado).
- [x] Testes automatizados cobrindo idempotência, concorrência, ausência de bloqueios indevidos e geração do comprovante.

## Comments

- Implementado via TDD em `tests/test_ticket_01_rep_p_idempotency.py`.
- Adicionado campo `idempotency_key` na tabela `marcacoes` com migração automática no `database.py`.
- Atribuição de NSR blindada com transação atômica `BEGIN IMMEDIATE` no SQLite.
- Remoção dos bloqueios indevidos no momento da batida, em conformidade com o Art. 79 da Portaria MTP 671.


