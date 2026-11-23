# 09: Aviso amigável, proteção contra duplicidade e relatório de erro fora do banco

**What to build:** Criar serviço de relatório externo (`logs/ponto_errors.log`) com mascaramento LGPD e código curto `ERR-...`; em falha na gravação oficial, retornar `"Algo deu errado. Tente novamente."` com `codigo_erro`.

**Blocked by:** 07

**Status:** resolved

- [ ] Falha oficial retorna `"Algo deu errado. Tente novamente."` e código `ERR-...`
- [ ] Relatório em `logs/ponto_errors.log` mascara CPF e omite foto, senha e tokens
