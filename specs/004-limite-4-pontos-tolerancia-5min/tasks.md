# Decomposição de Tarefas: Limite de 4 Pontos & Tolerância de 5 Minutos

> **Feature ID:** `004-limite-4-pontos-tolerancia-5min`  
> **Status:** Etapa 5 do Ciclo SDD (Tarefas Atômicas)  
> **Rastreabilidade GitHub:** Cada tarefa será criada como Issue no GitHub, commitada e enviada via `git push`.

---

## Tabela de Tarefas Executáveis

| ID | Título da Tarefa | Componente / Arquivos | Dependência | Status / Issue GitHub | Critério de Aceite (DoD) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`TASK-001`** | Regra de Limite de 4 Batidas, Tolerância de 5 min e Pendência do Gestor | `backend/main.py` | Nenhuma | [CONCLUÍDO - #6](https://github.com/Varto-Kai/sistema-de-pontos/issues/6) | 5ª batida rejeitada com HTTP 400. Batida com desvio > 5 min exige justificativa e gera ajuste pendente. |
| **`TASK-002`** | Endpoint de Consulta de Status da Jornada Diária | `backend/main.py` | `TASK-001` | [CONCLUÍDO - #7](https://github.com/Varto-Kai/sistema-de-pontos/issues/7) | Endpoint `GET /api/ponto/status-dia/{colab_id}` retorna contagem, horários e próxima etapa esperada. |
| **`TASK-003`** | Suíte de Testes Automatizados de Limite e Tolerância | `tests/test_ponto_limite_tolerancia.py` | `TASK-001`, `TASK-002` | [CONCLUÍDO - #8](https://github.com/Varto-Kai/sistema-de-pontos/issues/8) | Testes automatizados passando 100%: 4 batidas, bloqueio da 5ª, desvio > 5 min e geração de ajuste. |
| **`TASK-004`** | Indicador Visual das 4 Etapas e Card de Justificativa na UI | `frontend/index.html` | Nenhuma | [CONCLUÍDO - #9](https://github.com/Varto-Kai/sistema-de-pontos/issues/9) | Chips visuais das 4 etapas diárias e card de justificativa condicional para desvio > 5 min. |
| **`TASK-005`** | Lógica de Verificação em Tempo Real e Bloqueio na UI | `frontend/app.js` | `TASK-004`, `TASK-002` | [CONCLUÍDO - #10](https://github.com/Varto-Kai/sistema-de-pontos/issues/10) | Atualização do status em tempo real, bloqueio da 5ª batida e envio de justificativa para o gestor. |
| **`TASK-006`** | Verificação Ponta a Ponta & Sincronização com GitHub | `specs/`, `frontend/`, `backend/` | Todas | [CONCLUÍDO](https://github.com/Varto-Kai/sistema-de-pontos) | Testes verdes, issues do GitHub fechadas e branch `main` sincronizada via `git push`. |
