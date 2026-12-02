# Decomposição de Tarefas: Tela de Login Segura e RBAC

> **Feature ID:** `003-tela-login-segura`  
> **Status:** Etapa 5 do Ciclo SDD (Tarefas Atômicas)  
> **Rastreabilidade GitHub:** Cada tarefa será executada, commitada e enviada via `git push`.

---

## Tabela de Tarefas Executáveis

| ID | Título da Tarefa | Componente / Arquivos | Dependência | Status / Issue GitHub | Critério de Aceite (DoD) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`TASK-001`** | Implementação de Rate Limiting & Proteção Anti-Brute Force | `backend/security.py`, `backend/main.py` | Nenhuma | [CONCLUÍDO - #1](https://github.com/Varto-Kai/sistema-de-pontos/issues/1) | 5 falhas consecutivas bloqueiam temporariamente com HTTP 429 e `Retry-After`. Mensagem genérica contra enumeração. |
| **`TASK-002`** | Endpoints de Gestão de Sessão (`/api/auth/logout` e `/api/auth/me`) | `backend/main.py` | `TASK-001` | [CONCLUÍDO - #2](https://github.com/Varto-Kai/sistema-de-pontos/issues/2) | Logout invalida sessão e limpa cookies. `/me` retorna usuário autenticado com base no token. |
| **`TASK-003`** | Suíte de Testes Automatizados de Segurança de Autenticação | `tests/test_auth_security.py` | `TASK-001`, `TASK-002` | [CONCLUÍDO - #3](https://github.com/Varto-Kai/sistema-de-pontos/issues/3) | Testes automatizados passando 100%: login sucesso, senha incorreta 401, rate limit 429 e logout. |
| **`TASK-004`** | Construção da Interface da Tela de Login Responsiva | `frontend/index.html` | Nenhuma | [CONCLUÍDO - #4](https://github.com/Varto-Kai/sistema-de-pontos/issues/4) | Card em tela cheia limpo, campos estilizados, botão de revelar senha e barra de atalhos rápidos de demonstração. |
| **`TASK-005`** | Lógica de Login, Cronômetro Regressivo de Rate Limit e RBAC | `frontend/app.js` | `TASK-004`, `TASK-001` | [CONCLUÍDO - #5](https://github.com/Varto-Kai/sistema-de-pontos/issues/5) | Submissão com Enter, bloqueio visual com contagem regressiva em caso de 429, logout funcional e redirecionamento por role. |
| **`TASK-006`** | Verificação Ponta a Ponta & Sincronização com GitHub | `specs/`, `frontend/`, `backend/` | Todas | [CONCLUÍDO](https://github.com/Varto-Kai/sistema-de-pontos) | Todos os testes verdes, documentação atualizada e código sincronizado via `git push origin main`. |
