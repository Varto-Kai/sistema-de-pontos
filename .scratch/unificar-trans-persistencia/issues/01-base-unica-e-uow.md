# 01: Criar a base única de acesso ao banco e corrigir falhas do controle central

**What to build:** Criar `SqlRepositoryBase`, corrigir `SqlUnitOfWork` (travas separadas e registro de falhas no rollback), corrigir confirmação antecipada em `SqlEventStoreRepository` e ajustar `database.py` (timeout no SQLite e tabela de marcas de projeção).

**Blocked by:** None (can start immediately)

**Status:** resolved

- [ ] `SqlRepositoryBase` reutiliza conexão emprestada sem confirmar ou fechar antes da hora
- [ ] `SqlUnitOfWork` suporta `lock_mode` separado (`nsr` e `admin`) e registra erros ao desfazer
- [ ] `SqlEventStoreRepository` só confirma quando é dono da conexão
- [ ] Testes unitários da base única passam localmente
