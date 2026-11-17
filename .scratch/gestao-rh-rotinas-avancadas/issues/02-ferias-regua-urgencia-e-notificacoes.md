# 02: TASK-124 - Régua de Urgência de Férias & Notificações Idempotentes por E-mail

**GitHub:** #127

**What to build:**
Implementar a esteira de monitoramento preventivo de férias baseada no término do período concessivo (`data_limite_concessao`) em 4 faixas visuais (Normal >90d, Média Urgência 61–90d, Urgente 31–60d, Crítico ≤30d com risco de dobra Art. 137 CLT), com supressão inteligente de alertas se `saldo_disponivel == 0` e disparo diário idempotente de e-mails via `EmailSenderPort` para colaborador e gestor imediato.

**Blocked by:** 01 (TASK-123)

**Status:** ready-for-agent

- [ ] DDL em `backend/database.py` criando tabela `ferias_notificacoes_enviadas` com restrição única por período, marco e destinatário.
- [ ] Enriquecimento de `backend/domains/ferias.py` com cálculo de faixas de urgência, supressão de saldo zerado e caso de uso `executar_regua_notificacoes_ferias_dominio`.
- [ ] Endpoint `POST /api/ferias/notificacoes/executar-regua` em `backend/routers/ferias.py`.
- [ ] Badges visuais de urgência e contador regressivo até o limite concessivo em `GestaoFeriasPage.tsx`.
- [ ] Testes automatizados em `tests/test_ferias_regua.py`.
