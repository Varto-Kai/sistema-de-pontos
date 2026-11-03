# Decomposição de Tarefas: Feature 005 - Tela de Bater Ponto Minimalista e Bloqueio de Acesso Cruzado

> **Feature ID:** `005-tela-bater-ponto-minimalista`  
> **Status:** ETAPA 5 DO CICLO SDD  
> **Governança:** Cada tarefa vira uma Issue no GitHub antes da codificação, recebe commit atômico e push.

---

## Lista de Tarefas

### `TASK-011`: Backend - Validação de Senha e Bloqueio de Acesso Cruzado em `/api/ponto/registrar`
- **Descrição:** Atualizar `RegistroPontoRequest` com campo `senha: str`. No endpoint `registrar_ponto`, bloquear qualquer tentativa de registro cruzado (`colaborador_id != user["colaborador_id"]`) retornando HTTP 403 Forbidden. Validar a senha contra o hash criptográfico do usuário antes de persistir a batida.
- **Critério de Aceite:** Tentativas de registrar ponto de outro colaborador resultam em 403. Senha inválida resulta em 401. Próprio colaborador com senha correta registra normalmente.
- **Arquivo Alvo:** `backend/main.py`

### `TASK-012`: Frontend - Redesenho Minimalista da Tela de Bater Ponto
- **Descrição:** Redesenhar a interface da aba de registro (`aba-registro` em `frontend/index.html`) para conter estritamente: Identificador do Usuário (login), Campo de Senha, Data Atual, Relógio Digital em Tempo Real e Botão "Registrar". Remover comprovantes e listas de marcações brutas da tela.
- **Critério de Aceite:** Layout limpo, responsivo, centralizado, sem elementos de comprovante ou tabelas de marcação recentes na tela de ponto.
- **Arquivo Alvo:** `frontend/index.html`, `frontend/style.css`

### `TASK-013`: Frontend - Integração de Script de Ponto Minimalista
- **Descrição:** Atualizar `frontend/app.js` para preencher automaticamente o campo de login com a identidade do usuário logado, coletar a senha digitada no momento do registro, enviar ao backend e exibir feedback limpo pós-sucesso.
- **Critério de Aceite:** Fluxo de bater ponto executa com senha, valida campos e exibe feedback imediato limpando a senha.
- **Arquivo Alvo:** `frontend/app.js`

### `TASK-014`: Testes Automatizados de Bloqueio Cruzado e Validação de Senha
- **Descrição:** Criar `tests/test_ponto_minimalista_bloqueio_cruzado.py` cobrindo registro legítimo, rejeição por senha incorreta, bloqueio de registro cruzado (403) e admin sem vínculo (400).
- **Critério de Aceite:** Todos os novos testes e testes legados passam com 100% de sucesso.
- **Arquivo Alvo:** `tests/test_ponto_minimalista_bloqueio_cruzado.py`

### `TASK-015`: Sincronização GitHub e Fechamento de Issues
- **Descrição:** Criar as issues no GitHub, associar os commits a cada tarefa, fechar as issues após validação dos testes e realizar `git push origin main`.
- **Critério de Aceite:** Repositório sincronizado e limpo.
