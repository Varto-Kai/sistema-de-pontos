# 08: Atualizar telas de consulta de forma isolada com retomada automática

**What to build:** Após confirmar o registro oficial, tentar atualizar `marcacoes` (e `ajustes`) imediatamente em transação isolada atualizando `projection_watermarks`; implementar `sincronizar_projecoes_pendentes()` para recuperação automática em falhas ou reinicializações.

**Blocked by:** 07

**Status:** resolved

- [ ] Falha na projeção não cancela a batida oficial (retorna HTTP 200 com comprovante válido)
- [ ] `sincronizar_projecoes_pendentes()` restaura marcações faltantes sem duplicar
