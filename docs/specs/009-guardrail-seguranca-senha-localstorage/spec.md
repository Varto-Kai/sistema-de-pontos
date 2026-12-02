# Especificação: Guardrail de Segurança Contra Senhas em Claro no Armazenamento Local

## Metadados
- **ID da Feature:** `009-guardrail-seguranca-senha-localstorage`
- **Issue GitHub:** [#54](https://github.com/Varto-Kai/sistema-de-pontos/issues/54)
- **Status:** Aprovado
- **Decisão Arquitetural Vinculada:** [`ADR-004: Credencial Offline Assinada (HMAC-SHA256) e Mitigação de Senha em Claro no Navegador`](../../docs/adr/ADR-004-credencial-offline-assinada.md)
- **Data:** 2026-11-06

---

## 1. Contexto e Problema de Segurança

No protótipo inicial do sistema, a fila de contingência offline salvava o objeto da batida diretamente no `localStorage` incluindo a propriedade `senha` em texto claro para posterior sincronização com o backend.
O [`ADR-004`](../../docs/adr/ADR-004-credencial-offline-assinada.md) revogou essa prática, instituindo o modelo de credenciais offline assinadas por HMAC-SHA256 com derivação Web Crypto AES-GCM/PBKDF2.

Com a consolidação do Frontend Único na TASK-055 (remoção de `frontend/app.js` e `frontend/legacy/`), o código legado que realizava essa gravação insegura foi eliminado.

Entretanto, para garantir **não-regressão permanente** e compliance com a Portaria MTP nº 671/2021 e LGPD (Art. 46 - Segurança da Informação), é obrigatória a presença de um **Guardrail Estático Automatizado** integrado à suíte de testes do repositório.

---

## 2. Requisitos Funcionais (RF)

- **RF-001 (Proibição Absoluta de Credenciais em Storage Web):** Nenhuma credencial em texto claro (`senha`, `password`, senhas de usuários ou secrets criptográficos crus) pode ser gravada em mecanismos de armazenamento persistente do cliente (`localStorage`, `sessionStorage`, `IndexedDB`).
- **RF-002 (Estrutura da Fila Offline em Repouso):** A fila offline do frontend (`useOfflineQueueStore`) deve serializar estritamente os campos canônicos autorizados pelo ADR-004:
  - Metadados da marcação (`colaborador_id`, `data_hora_marcacao`, `marcador_monotonico`, `idempotency_key`, `device_id`, etc.)
  - `credencial_offline_id`
  - `assinatura_offline` (HMAC-SHA256)
  - Fica terminantemente vedada a presença de chave/atributo `senha` ou `password`.
- **RF-003 (Teste Estático de Varredura Preventiva):** A suíte de testes deve conter um teste estático (`tests/test_ticket_13_seguranca_storage_senha_claro.py`) que:
  1. Varre recursivamente os arquivos-fonte do frontend (`frontend/src/`, scripts e htmls, ignorando `node_modules` e `dist`).
  2. Detecta padrões sintáticos de gravação em storage (`localStorage.setItem`, `sessionStorage.setItem`, atribuições de storage) associados a identificadores de senhas (`senha`, `password`).
  3. Falha ruidosamente (assert) caso qualquer tentativa de gravação de senha em texto claro seja introduzida.
  4. Possui teste de controle negativo (prova de regressão) comprovando que, se um código com `localStorage.setItem('...', senha)` for analisado, o detector acusa a violação imediatamente.

---

## 3. Critérios de Aceitação (DoD)

1. [x] Zero ocorrências de gravação de `senha` ou `password` em `localStorage`/`sessionStorage` no código fonte do frontend (`frontend/src/`).
2. [x] O tipo TypeScript da fila offline (`OfflineSignedPunch` / `OfflineQueueStore`) não possui campo `senha`.
3. [x] Teste estático implementado em `tests/test_ticket_13_seguranca_storage_senha_claro.py`.
4. [x] O teste estático falha contra códigos vulneráveis (prova sintética) e passa 100% verde contra o codebase atual.
5. [x] 100% da suíte `pytest` passa com sucesso.
6. [x] Banco de dados de teste limpo via `python reset_ambiente.py`.

