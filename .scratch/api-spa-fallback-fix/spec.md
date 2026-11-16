# Especificação: Correção de Fallback SPA e Tratamento Defensivo de JSON (TASK-107 / Issue #108)

## 1. Contexto e Motivação
Ao abrir a folha de ponto (`TimesheetPage`), usuários enfrentavam o erro:
`Erro ao carregar folha de ponto: JSON.parse: unexpected character at line 1 column 1 of the JSON data`.

O motivo técnico decorre do fallback de Single Page Application (SPA) configurado em `backend/main.py` (`serve_spa`). O endpoint catch-all `/{full_path:path}` respondia com `index.html` (HTTP 200 OK) para qualquer rota GET não casada, inclusive requisições sob o prefixo `/api/`. Quando um endpoint da API não existia, mudava de assinatura ou o servidor rodava uma versão prévia à migração, o frontend recebia HTML em vez de JSON, causando o erro de parse sintático ao tentar decodificar a tag `<!DOCTYPE html>`.

## 2. Requisitos Técnicos
1. **Rejeição Estrita de API em `serve_spa` (`backend/main.py`)**:
   - Rotas que começam com `api/` ou sejam `api` nunca devem retornar o arquivo `index.html`.
   - Se uma rota `/api/*` alcançar `serve_spa`, deve responder imediatamente com `JSONResponse(status_code=404, content={"detail": f"Rota de API não encontrada: /{full_path}"})`.

2. **Tratamento Defensivo no Cliente HTTP (`frontend/src/core/api/client.ts`)**:
   - `apiClient` deve validar o `Content-Type` da resposta antes de invocar `response.json()`.
   - Caso uma resposta com status 200 retorne payload HTML (iniciando com `<`), deve disparar um `ApiError` explícito e amigável: `"Resposta inesperada do servidor (HTML recebido em vez de JSON). Verifique se o endpoint da API existe."`.
   - Caso o payload não seja JSON válido, tratar graciosamente via `ApiError`.

3. **Verificação dos Endpoints de Tratamento (`backend/routers/ptrp.py`)**:
   - Manter compatibilidade bidirecional: tanto `/api/tratamento/{colaborador_id}/{mes_ano}` quanto `/api/tratamento/{colaborador_id}?mes_ano=...` devem responder JSON consistente.

4. **Testes Automatizados**:
   - Teste de integração garantindo que `GET /api/rota_inexistente` retorne HTTP 404 com payload JSON.
   - Teste garantindo que rotas normais de frontend como `GET /espelho` continuem servindo o `index.html` (HTTP 200).
   - Teste validando os endpoints de apuração de ponto.
