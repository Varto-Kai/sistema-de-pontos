# 03: Migrar cadastros e rotinas de RH para a base única de banco

**What to build:** Migrar os repositórios de RH e administrativos (`colaboradores`, `atestados`, `pendencias`, `assinaturas`, `ferias`, `documentos`, `admissoes`, `totens` e `shared_queries.py`) para `SqlRepositoryBase`.

**Blocked by:** 01

**Status:** resolved

- [ ] Todos os repositórios auxiliares herdam de `SqlRepositoryBase`
- [ ] `shared_queries.py` aceita conexão compartilhada
- [ ] `git grep "get_connection(" backend/repositories/` aponta apenas para `base.py` e `unit_of_work.py`
