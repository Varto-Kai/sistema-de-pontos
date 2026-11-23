# 05: Mover a fila do número sequencial do ponto (NSR) para a camada de banco

**What to build:** Remover `iniciar_transacao_nsr`, `confirmar_transacao` e `desfazer_transacao` de `RepPRepositoryPort` e do domínio `rep_p.py`, movendo o controle de trava `nsr` para `SqlUnitOfWork` dentro do repositório.

**Blocked by:** 02

**Status:** resolved

- [ ] Nenhum método de transação SQL resta em `RepPRepositoryPort` ou `rep_p.py`
- [ ] Geração de NSR sob concorrência continua sequencial e sem furos
