# Checklist de Requisitos: Feature 006 - Correções do Code Review

- [x] **CH-001 (Backend - Senha Estrita):** `senha: str` obrigatória em `RegistroPontoRequest` com validação compulsória de hash criptográfico.
- [x] **CH-002 (Backend - Testes Atualizados):** Todas as chamadas de teste atualizadas para fornecer credenciais legítimas no payload.
- [x] **CH-003 (Frontend - Modal de Comprovante):** Modal `#modal-comprovante-fiscal` implementado para visualização sob demanda com NSR e Hash SHA-256.
- [x] **CH-004 (Frontend - Tabela de Marcações no Tratamento):** Tabela de marcações brutas relocalizada para a aba de Tratamento (PTRP).
- [x] **CH-005 (Frontend - Remoção de Dead Code):** Seletores DOM corrigidos em `exibirComprovante()`, `copiarHash()` e `carregarHistoricoMarcacoes()`.
- [x] **CH-006 (Preservação do Item B):** Indicador de relógio sincronizado e badge de progresso de jornada preservados na tela minimalista.
