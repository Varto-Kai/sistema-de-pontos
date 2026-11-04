# Especificação Funcional: Correções do Code Review — Validação Estrita de Senha e Relocação de Comprovantes

> **Feature ID:** `006-correcoes-review-comprovante-seguranca`  
> **Status:** ESPECIFICAÇÃO & CLARIFICAÇÃO (Etapas 2 e 3 do Ciclo SDD)  
> **Origem:** Code Review via skill `code-review` da pasta `engineering`  
> **Prioridade:** P1 (Alta / Compliance Portaria 671 e Segurança OWASP)  

---

## 1. Visão Geral & Objetivos

Esta especificação formaliza a resolução dos apontamentos levantados no Code Review independente de dois eixos (Standards e Spec), garantindo aderência irredutível à Constituição do Projeto e às normas da Portaria 671/2021:

1. **Validação Estrita e Inviolável de Senha no Backend (`RF-001` / Standards #1 & Spec c.1):**
   - Tornar o campo `senha: str` obrigatório em `RegistroPontoRequest` no backend, eliminando a possibilidade de omitir ou enviar `null` para burlar a autenticação de presença.
   - Rejeição com HTTP 422 se ausente e HTTP 401 se incorreta, assegurando não-repúdio estrito.
2. **Relocação de Comprovantes Fiscais e Histórico de Batidas (`RF-002` / Spec a & Standards #2):**
   - Implementar na interface um modal/painel acessível sob demanda para consulta de Comprovante de Registro de Ponto (com NSR, carimbo NTP, CPF mascarado e Hash SHA-256 encadeado).
   - Relocar a tabela de marcações brutas recentes para a aba de Tratamento (PTRP) / Histórico do Colaborador, eliminando seletores órfãos e código morto no frontend (`exibirComprovante`, `copiarHash`, `carregarHistoricoMarcacoes`).
3. **Eliminação de Primitive Obsession (`RF-003` / Standards #3):**
   - Tipar e utilizar os coletores e modos gerenciados pelo estado da aplicação no envio da batida de ponto em `frontend/app.js`.
4. **Manutenção Consciente dos Indicadores de Jornada (Decisão de Produto sobre Spec b):**
   - Manter o badge de progresso diário (`--/4 batidas hoje`) e a tag de status `"Horário Oficial Sincronizado"`, aprovados expressamente pelo usuário como benéficos à UX.

---

## 2. Requisitos Funcionais Numerados

- **`RF-001` (Senha Obrigatória no Backend):**
  - O contrato Pydantic `RegistroPontoRequest` deve exigir `senha: str = Field(..., min_length=1)`.
  - O endpoint `/api/ponto/registrar` deve validar obrigatoriamente a senha contra `user["senha_hash"]`.
  - Tentativas sem senha retornam HTTP 422; senhas incorretas retornam HTTP 401.
- **`RF-002` (Modal de Comprovante Fiscal Sob Demanda):**
  - Disponibilizar modal `#modal-comprovante-fiscal` acessível quando o usuário clica em "Ver Comprovante" no toast/feedback ou ao selecionar uma marcação no espelho/tratamento.
  - Exibir NSR, data/hora da marcação, nome, CPF mascarado, coletor e hash SHA-256 com botão de cópia.
- **`RF-003` (Relocação da Tabela de Marcações Recentes):**
  - A tabela de marcações brutas recentes `#tabela-marcacoes-body` deve ser realocada para a aba de Tratamento (`aba-tratamento`), permitindo auditoria das marcações do dia.
- **`RF-004` (Saneamento de Código do Frontend):**
  - `frontend/app.js` deve atualizar `exibirComprovante` e `carregarHistoricoMarcacoes` para manipular os elementos existentes e ativos, sem erros no console.

---

## 3. Casos de Borda e Erros (`EC-xxx`)

- **`EC-001` (Chamada de API sem campo `senha`):** Retorna `HTTP 422 Unprocessable Entity` com detalhe claro de validação.
- **`EC-002` (Tentativa de visualização de comprovante sem batida selecionada):** O modal exibe mensagem instruindo a selecionar uma marcação válida.
