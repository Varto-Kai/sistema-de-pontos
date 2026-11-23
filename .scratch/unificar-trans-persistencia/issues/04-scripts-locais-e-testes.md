# 04: Atualizar scripts locais e testes automatizados para a base única

**What to build:** Atualizar `seed_data.py`, `seed_demo_executivo.py` e `reset_ambiente.py` para usar `SqlUnitOfWork`, mantendo funcionamento local sem PostgreSQL instalado.

**Blocked by:** 02, 03

**Status:** resolved

- [ ] Scripts de carga e reset usam `SqlUnitOfWork`
- [ ] `python reset_ambiente.py` executa sem erros no banco local
