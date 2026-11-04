# Decomposição de Tarefas: Feature 006 - Correções do Code Review

> **Feature ID:** `006-correcoes-review-comprovante-seguranca`  
> **Status:** ETAPA 5 DO CICLO SDD  

---

## Lista de Tarefas

### `TASK-016`: Backend - Validação Compulsória de Senha (RF-001)
- **Descrição:** Alterar `RegistroPontoRequest.senha` para campo obrigatório `Field(..., min_length=1)`. Exigir e verificar a senha incondicionalmente em `/api/ponto/registrar`.
- **Critério de Aceite:** Omissão de senha retorna HTTP 422; senha inválida retorna HTTP 401; senha válida registra com sucesso.
- **Arquivo Alvo:** `backend/main.py`

### `TASK-017`: Frontend - Implementação do Modal de Comprovante Fiscal e Relocação de Histórico (RF-002 & RF-003)
- **Descrição:** Adicionar modal `#modal-comprovante-fiscal` em `frontend/index.html` e relocar `#tabela-marcacoes-body` para a aba de Tratamento (`aba-tratamento`).
- **Critério de Aceite:** O usuário pode abrir e consultar o comprovante fiscal sob demanda sem poluir a tela principal de bater ponto. Tabela de marcações brutas renderiza na aba de tratamento.
- **Arquivo Alvo:** `frontend/index.html`

### `TASK-018`: Frontend - Saneamento de Código e Eliminação de Dead Code (RF-004)
- **Descrição:** Em `frontend/app.js`, conectar `abrirModalComprovante`, remover referências órfãs e utilizar `estado.coletorSelecionado` e `estado.modoOffline`.
- **Critério de Aceite:** Zero erros de elemento DOM não encontrado no console ao registrar ponto ou consultar marcações.
- **Arquivo Alvo:** `frontend/app.js`

### `TASK-019`: Testes Automatizados e Sincronização GitHub
- **Descrição:** Atualizar testes legados e adicionar teste para omissão de senha (422). Criar e fechar as issues no GitHub e executar commit e push.
- **Critério de Aceite:** Todas as 4 suítes de testes passando 100%, issues fechadas e repositório limpo.
- **Arquivo Alvo:** `tests/test_ponto_minimalista_bloqueio_cruzado.py`, `tests/test_ponto_limite_tolerancia.py`
