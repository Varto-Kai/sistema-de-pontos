# Issue 01: Corrigir fallback SPA para rotas de API e tratamento defensivo de JSON

Status: resolved
GitHub-Issue: #108
Task: TASK-107

## Contexto
O fallback SPA `serve_spa` em `backend/main.py` serve `index.html` para requisições sob `/api/*` que não encontram rota registrada no FastAPI. Isso causa erros crípticos de parse JSON no frontend quando requisições da folha de ponto falham ou ficam sem match.

## Critérios de Aceite
- [x] `serve_spa` retorna JSON 404 para qualquer caminho iniciando em `api/` ou igual a `api`.
- [x] `apiClient` valida Content-Type e intercepta respostas HTML inesperadas, lançando `ApiError` legível.
- [x] Testes automatizados cobrem o comportamento de 404 para `/api/*` e fallback 200 para rotas de UI.
- [x] Rebuild do frontend e reinicialização do backend aplicados com sucesso.
