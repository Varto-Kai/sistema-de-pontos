# 04: TASK-126 - Hub Centralizado de Relatórios Gerenciais DP em XLSX e CSV

**GitHub:** #129

**What to build:**
Permitir a exportação dos 4 relatórios gerenciais consolidados da operação (Espelho da Competência, Extrato de Banco de Horas, Desvios/Inconsistências de Coleta e Absenteísmo & Atestados) em XLSX estilizado no tema Deep Oceanic e CSV `utf-8-sig` delimitado por ponto e vírgula, com respeito estrito ao escopo RBAC do solicitante.

**Blocked by:** 01 (TASK-123), 03 (TASK-125)

**Status:** ready-for-agent

- [ ] Domínio `backend/domains/relatorios_gerenciais.py` com agregadores de dados e geradores binários de XLSX (OpenPyXL com tema Deep Oceanic) e CSV brasileiro.
- [ ] Endpoint `GET /api/relatorios/exportar` com parâmetros de tipo, competência, unidade, setor e formato.
- [ ] Nova página `RelatoriosGerenciaisPage.tsx` no DP com seleção de relatório, filtros, métricas e download com 1 clique.
- [ ] Link de navegação adicionado na `AppSidebar.tsx` e registro de rota no `App.tsx`.
- [ ] Testes automatizados em `tests/test_relatorios_exportacao.py`.
