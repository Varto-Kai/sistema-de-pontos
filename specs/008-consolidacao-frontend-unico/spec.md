# Especificação: Consolidação do Frontend Único em React 19 (ADR-001)

## Metadados
- **ID da Feature:** `008-consolidacao-frontend-unico`
- **Issue GitHub:** [#55](https://github.com/Varto-Kai/sistema-de-pontos/issues/55)
- **Status:** Aprovado
- **Decisão Arquitetural Vinculada:** [`ADR-001: Definição da Stack Tecnológica e Critérios de Eficiência`](../../docs/adr/ADR-001-stack-tecnologica.md)
- **Data:** 2026-11-06

---

## 1. Contexto e Problema de Negócio & Arquitetura

O sistema Kairós passou por uma modernização arquitetural formalizada no ADR-001, que definiu a stack oficial do frontend como **Vite + React 19 + TypeScript + Tailwind CSS** dentro de `frontend/src/`.

Entretanto, remanescentes do protótipo monolítico vanilla ainda residiam no repositório:
1. `frontend/app.js` (script monolítico com ~2.000 linhas)
2. `frontend/legacy/` (pasta com cópias defasadas de `app.js` e `index.html`)
3. `frontend/mobile-card.html` (tela HTML isolada descartada)
4. Submódulo / gitlink Git órfão `sistema-de-pontos` (modo 160000 no índice do Git)
5. Fallback estático silencioso em `backend/main.py:53-58`, que servia a pasta `frontend/legacy` caso `frontend/dist` não existisse.
6. Testes E2E legados executando sobre a interface descartada em vez da SPA oficial.

Essa bifurcação gera débito técnico grave, risco de segurança (exposição de senhas ou fluxos não auditados), falso-positivos em testes e viola a Constituição do Projeto (Artigo I: Primazia da Especificação e Artigo VII: Simplicidade).

---

## 2. Requisitos Funcionais (RF)

- **RF-001 (Single Frontend Source):** O repositório deve manter uma única implementação de interface com o usuário: a SPA React 19 em `frontend/src/`, empacotada via Vite em `frontend/dist`.
- **RF-002 (Eliminação Completa de Legados):** As árvores `frontend/app.js`, `frontend/legacy/` e `frontend/mobile-card.html` devem ser completamente expurgadas do versionamento.
- **RF-003 (Remoção do Gitlink Órfão):** A referência de submódulo/gitlink `sistema-de-pontos` no índice do Git deve ser removida de forma limpa.
- **RF-004 (Serviço Estático Estrito no Backend):** O `backend/main.py` deve servir unicamente o bundle de produção `frontend/dist` (ou modo de desenvolvimento documentado), sem qualquer tentativa de resolução para pastas legadas. Caso `frontend/dist` não exista em tempo de execução, deve emitir mensagem explícita e não montar rotas fantasmas.
- **RF-005 (Build Tipado Limpo):** O comando `npm run build` (`tsc -b && vite build`) em `frontend/` deve compilar com zero erros de tipagem TypeScript e gerar os artefatos estáticos em `frontend/dist/`.
- **RF-006 (Alinhamento dos Testes E2E):** Todos os testes automatizados da aplicação (incluindo testes de integração de interface e fluxos Playwright) devem ser executados e validados contra os seletores e fluxos da aplicação React 19 ou fixtures canônicas sem dependência do código legado.

---

## 3. Critérios de Aceitação (DoD)

1. [x] Zero arquivos `.js` monolíticos legados em `frontend/`.
2. [x] Pasta `frontend/legacy/` inexistente.
3. [x] Submódulo `sistema-de-pontos` removido do índice git (`git status` limpo quanto a gitlinks).
4. [x] Compilação `npm run build` gera com sucesso `frontend/dist/index.html` e assets JS/CSS versionados.
5. [x] `backend/main.py` não contém referências a `frontend_legacy`.
6. [x] 100% dos testes da suite (`pytest`) passam com sucesso.
7. [x] Banco de dados de teste limpo após execução (`python reset_ambiente.py`).

