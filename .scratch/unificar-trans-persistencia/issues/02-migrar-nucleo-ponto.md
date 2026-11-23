# 02: Migrar o núcleo de ponto e jornada para a base única de banco

**What to build:** Migrar os repositórios principais (`SqlIdentidadeRepository`, `SqlRepPRepository`, `SqlCltRepository`, `SqlPtrpRepository`, `SqlFiscalRepository`, `SqlEscalasProjectionRepository`) para `SqlRepositoryBase`, removendo chamadas avulsas de `get_connection()`.

**Blocked by:** 01

**Status:** resolved

- [ ] Todos os repositórios de `sql_repositories.py` herdam de `SqlRepositoryBase`
- [ ] Nenhum acesso avulso de `get_connection()` resta em `sql_repositories.py`
- [ ] Suíte de testes continua passando sem regressões
