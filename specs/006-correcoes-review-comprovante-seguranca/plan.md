# Plano Técnico: Feature 006 - Correções do Code Review

> **Feature ID:** `006-correcoes-review-comprovante-seguranca`  
> **Status:** ETAPA 4 DO CICLO SDD (PLANO TÉCNICO)  
> **Portão de Qualidade 1:** APROVADO  

---

## 1. Modificações de Backend (`backend/main.py`)

1. **Assinatura do Schema Pydantic:**
   ```python
   class RegistroPontoRequest(BaseModel):
       colaborador_id: Optional[int] = None
       senha: str = Field(..., min_length=1, description="Senha do colaborador para confirmação de presença")
       tipo_coletor: str = "02"
       indicador_conexao: str = "0"
       latitude: Optional[float] = None
       longitude: Optional[float] = None
       precisao_gps: Optional[float] = 10.0
       foto_base64: Optional[str] = None
       data_hora_custom: Optional[str] = None
       justificativa: Optional[str] = None
   ```
2. **Validação Inviolável no Endpoint `/api/ponto/registrar`:**
   - Remover qualquer verificação condicional `if req.senha is not None:`.
   - Executar validação direta:
     ```python
     if not SecurityEngine.verify_password(req.senha, user.get("senha_hash", "")):
         raise HTTPException(
             status_code=401,
             detail="Senha incorreta. Confirme suas credenciais para registrar o ponto."
         )
     ```

---

## 2. Modificações de Frontend (`frontend/index.html` e `frontend/app.js`)

1. **Novo Modal de Comprovante Fiscal (`#modal-comprovante-fiscal`):**
   - Inserido no final de `frontend/index.html` (junto aos outros modais).
   - Renderiza: NSR formatado (`#comp-nsr`), Data/Hora NTP (`#comp-horario`), Colaborador e CPF mascarado (`#comp-colab`), Coletor (`#comp-coletor`), e Hash SHA-256 (`#comp-hash`) com botão de cópia.
   - Botão de fechar e atalho no feedback de sucesso do ponto (*"Ponto registrado! [Ver Comprovante]"*).
2. **Relocação da Tabela de Marcações Recentes (`#tabela-marcacoes-body`):**
   - Inserida na aba de Tratamento (`#aba-tratamento`), dentro de um card colapsável de auditoria de batidas brutas.
3. **Ajustes em `frontend/app.js`:**
   - Em `executarBatidaPonto()`, utilizar `estado.coletorSelecionado` e `estado.modoOffline ? '1' : '0'`.
   - No callback de sucesso, fornecer link/botão para acionar `abrirModalComprovante(data.comprovante)`.
   - Conectar `carregarHistoricoMarcacoes()` à tabela da aba de tratamento.

---

## 3. Estratégia de Testes Automatizados

1. **Atualização de Testes de Limite/Tolerância (`tests/test_ponto_limite_tolerancia.py`):**
   - Garantir que todas as chamadas de teste passem `senha: "colab123"`.
2. **Novo Teste de Validação Compulsória de Senha:**
   - Adicionar caso de teste comprovando que requisição com payload sem senha ou nula falha com HTTP 422.
