# Decomposição de Tarefas: Tela de Login Segura e RBAC

> **Feature ID:** `003-tela-login-segura`  
> **Status:** Etapa 5 do Ciclo SDD (Tarefas Atômicas)  
> **Rastreabilidade GitHub:** Cada tarefa será executada, commitada e enviada via `git push`.

---

## Tabela de Tarefas Executáveis

| ID | Título da Tarefa | Componente / Arquivos | Dependência | Critério de Aceite (DoD) |
| :--- | :--- | :--- | :--- | :--- |
| **`TASK-001`** | Implementação de Rate Limiting & Proteção Anti-Brute Force | `backend/security.py`, `backend/main.py` | Nenhuma | 5 falhas consecutivas bloqueiam temporariamente com HTTP 429 e `Retry-After`. Mensagem genérica contra enumeração. |
| **`TASK-002`** | Endpoints de Gestão de Sessão (`/api/auth/logout` e `/api/auth/me`) | `backend/main.py` | `TASK-001` | Logout invalida sessão e limpa cookies. `/me` retorna usuário autenticado com base no token. |
| **`TASK-003`** | Suíte de Testes Automatizados de Segurança de Autenticação | `tests/test_auth_security.py` | `TASK-001`, `TASK-002` | Testes automatizados passando 100%: login sucesso, senha incorreta 401, rate limit 429 e logout. |
| **`TASK-004`** | Construção da Interface da Tela de Login Responsiva | `frontend/index.html` | Nenhuma | Card em tela cheia limpo, campos estilizados, botão de revelar senha e barra de atalhos rápidos de demonstração. |
| **`TASK-005`** | Lógica de Login, Cronômetro Regressivo de Rate Limit e RBAC | `frontend/app.js` | `TASK-004`, `TASK-001` | Submissão com Enter, bloqueio visual com contagem regressiva em caso de 429, logout funcional e redirecionamento por role. |
| **`TASK-006`** | Verificação Ponta a Ponta & Sincronização com GitHub | `specs/`, `frontend/`, `backend/` | Todas | Todos os testes verdes, documentação atualizada e código sincronizado via `git push origin main`. |
