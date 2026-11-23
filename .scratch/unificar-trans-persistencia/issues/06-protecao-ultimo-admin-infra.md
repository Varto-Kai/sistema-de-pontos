# 06: Mover a proteção do último administrador para a camada de banco

**What to build:** Remover `iniciar_transacao_admin`, `confirmar_transacao` e `desfazer_transacao` de `IdentidadeRepositoryPort` e do domínio `identidade.py`, movendo a trava `admin` para `SqlUnitOfWork` dentro do repositório.

**Blocked by:** 02

**Status:** resolved

- [ ] Nenhum método de transação SQL resta em `IdentidadeRepositoryPort` ou `identidade.py`
- [ ] Alteração/desativação simultânea do último administrador continua protegida
