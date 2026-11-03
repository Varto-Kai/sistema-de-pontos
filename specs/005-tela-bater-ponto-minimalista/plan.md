# Plano Técnico: Feature 005 - Tela de Bater Ponto Minimalista e Bloqueio de Acesso Cruzado

> **Feature ID:** `005-tela-bater-ponto-minimalista`  
> **Status:** PLANEJAMENTO TÉCNICO (Etapa 4 do Ciclo SDD)  
> **Portão de Qualidade 1:** APROVADO  

---

## 1. Arquitetura da Solução

### 1.1 Frontend (`frontend/index.html` e `frontend/app.js`)
1. **Estrutura Visual da Aba "Bater Ponto" (`aba-registro`):**
   - Eliminar o layout de duas colunas com comprovante e tabela de histórico.
   - Criar um container centralizado, moderno e minimalista (`.ponto-card-minimalista`) inspirado no clean UI:
     - **Header do Ponto:** Exibição elegante da **Data Atual** (ex: *Terça-feira, 03 de Novembro de 2026*) e do **Relógio Digital em Tempo Real** (ex: *14:05:22*) com sincronização a cada segundo.
     - **Formulário de Ação:**
       - **Campo de Login / Identificador:** Input estilizado, desabilitado/somente leitura, preenchido automaticamente com o e-mail ou matrícula do usuário autenticado no sistema.
       - **Campo de Senha:** Input tipo `password` com ícone de toggle (olho para ver/ocultar senha), exigindo a senha do colaborador para confirmação e não-repúdio.
       - **Botão "Registrar":** Botão primário largo, destacado, com feedback visual ao clicar (loading state e confirmação por toast/alerta limpo).
       - **Área Condicional de Justificativa:** Se a batida detectada estiver fora da janela de tolerância de 5 minutos, exibe o campo de justificativa obrigatório antes de permitir a submissão.
2. **Remoções Estritas:**
   - Remover totalmente `#card-comprovante` da aba de bater ponto.
   - Remover totalmente a tabela `#tabela-marcacoes-body` da aba de bater ponto.
   - Os dados de histórico continuam disponíveis na aba de Perfil / Tratamento.

### 1.2 Backend (`backend/main.py`)
1. **Modelo de Requisição (`RegistroPontoRequest`):**
   - Adicionar campo `senha: str = Field(..., description="Senha do colaborador para confirmação")`.
2. **Segurança de Acesso e Bloqueio Cruzado (`registrar_ponto`):**
   - Obter usuário autenticado a partir do token JWT via `get_current_user`.
   - Verificar se `user["colaborador_id"]` existe. Caso contrário (usuário sem vínculo de colaborador), retornar `HTTP 400 Bad Request`.
   - **Bloqueio de Acesso Cruzado:** Se `payload.colaborador_id` for fornecido e for diferente de `user["colaborador_id"]`, abortar imediatamente com:
     `HTTPException(status_code=403, detail="Bloqueio de Acesso Cruzado: É terminantemente proibido registrar ponto por terceiros. O colaborador logado só pode registrar o próprio ponto.")`.
   - Forçar `colaborador_id = user["colaborador_id"]` para todas as operações subsequentes.
3. **Validação de Senha em Tempo de Batida:**
   - Recuperar o registro completo do usuário da tabela `usuarios` no SQLite.
   - Validar a senha informada utilizando `SecurityEngine.verify_password(payload.senha, usuario["senha_hash"])`.
   - Se inválida, retornar:
     `HTTPException(status_code=401, detail="Senha incorreta. Confirme suas credenciais para registrar o ponto.")`.

---

## 2. Estratégia de Testes Automatizados (`tests/test_ponto_minimalista_bloqueio_cruzado.py`)

1. **Teste 1 - Batida Válida:** Colaborador autenticado bate seu próprio ponto fornecendo a senha correta -> `HTTP 200 OK`.
2. **Teste 2 - Tentativa com Senha Incorreta:** Colaborador fornece senha errada -> `HTTP 401 Unauthorized`.
3. **Teste 3 - Tentativa de Registro Cruzado (Gestor tentando bater ponto de liderado):** Gestora autenticada tenta enviar payload com o `colaborador_id` do liderado -> `HTTP 403 Forbidden`.
4. **Teste 4 - Admin sem vínculo tentando bater ponto:** Admin sem `colaborador_id` tenta bater ponto -> `HTTP 400 Bad Request`.
5. **Teste 5 - Regressão:** Manter 100% de aprovação nos testes de autenticação, tolerância de 5 minutos e integridade de governança.
