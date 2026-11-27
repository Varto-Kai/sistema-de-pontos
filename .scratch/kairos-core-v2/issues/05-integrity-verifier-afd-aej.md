# 05: Verificação de Integridade Criptográfica e Geração Fiscal de AFD e AEJ

**What to build:**
Implementação do endpoint de verificação e auditoria de integridade da cadeia de registros (`GET /api/fiscal/verificar-integridade`) e geração dos arquivos oficiais de fiscalização: AFD (Arquivo Fonte de Dados - Anexo V da Portaria MTP nº 671/2021) e AEJ (Arquivo Eletrônico de Jornada - Anexo VI da Portaria 671). A rotina de verificação deve checar a estrita continuidade do NSR (sem saltos e sem duplicatas) e recalcular o hash SHA-256 encadeado de ponta a ponta, emitindo alerta para o gestor se houver inconsistência sem alterar registros. O AEJ deve listar detalhadamente horários contratuais, marcações realizadas, marcações incluídas e abonos com hashes e totais apurados.

**Blocked by:** 01: Atomocidade de NSR, Idempotência e Remoção de Restrições Indevidas no REP-P, 04: Motor de Ocorrências CLT: Intervalos Intrajornada, Interjornada de 11h e Limite de Horas Extras

**Status:** resolved
**Completed At:** 2026-11-04T12:02:00-03:00

- [x] Endpoint `/api/fiscal/verificar-integridade` que percorre todas as marcações ordenadas por NSR, valida sequência sem lacunas ($NSR_{i+1} = NSR_i + 1$), recalcula os digests SHA-256 e o encadeamento e retorna relatório de auditoria (status íntegro ou lista de anomalias com o primeiro NSR afetado).
- [x] Exportação do AFD em formato texto oficial (Registro 1 Cabeçalho, Registro 7 Marcações com NSR e Hash SHA-256, Registro 9 Trailer com totais de registros).
- [x] Exportação do AEJ em formato oficial JSON / texto estruturado (Anexo VI) contendo empregador, empregados, horários contratuais, marcações do REP-P, marcações incluídas no PTRP e demonstrativo de apuração.
- [x] Garantia de que marcações incluídas manualmente pelo gestor nunca entram na cadeia do AFD e aparecem devidamente tipificadas no AEJ.
- [x] Testes de ponta a ponta garantindo a validação da cadeia e a geração correta dos arquivos fiscais.
