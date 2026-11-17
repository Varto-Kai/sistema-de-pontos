# 01: TASK-123 - Hierarquia Organizacional Multi-Nível (Unidade > Setor > Equipes) e Resolução de Escopo RBAC

**GitHub:** #126

**What to build:**
Refletir a hierarquia real da operação criando as entidades de organograma `unidades`, `setores` (com `gerente_colaborador_id`) e `equipes` (com `supervisor_colaborador_id`), com migração idempotente e retrocompatível de colaboradores existentes. Atualizar a resolução canônica de liderança em `listar_liderados_gestor_sql` para que Gerente de Setor enxergue todas as equipes do setor, Supervisor de Equipe enxergue estritamente sua equipe direta e DP/Admin enxergue escopo global, expondo `GET /api/organograma/estrutura` e seletores no cadastro de colaboradores.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Migração DDL idempotente em `backend/database.py` criando `unidades`, `setores`, `equipes` e FKs em `colaboradores` com população automática de Matriz e setores legados.
- [ ] Refatoração de `listar_liderados_gestor_sql` em `backend/repositories/shared_queries.py` com navegação na hierarquia multi-nível.
- [ ] Endpoint `GET /api/organograma/estrutura` em `backend/routers/colaboradores.py`.
- [ ] Seletores em cascata de Unidade, Setor e Equipe na interface de gestão de colaboradores.
- [ ] Testes automatizados em `tests/test_hierarquia_rbac.py` validando os 3 níveis de escopo e retrocompatibilidade.
