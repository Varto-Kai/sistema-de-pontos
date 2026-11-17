# Ciclo de Vida Obrigatório de Features (Feature Lifecycle Pipeline)

Este documento estabelece o protocolo operacional padrão e inviolável para o desenvolvimento de qualquer nova funcionalidade (*feature*), refatoração estrutural ou expansão de escopo no ecossistema Kairós.

---

## O Pipeline em 5 Etapas

Toda e qualquer demanda de feature solicitada ao agente **DEVE OBRIGATORIAMENTE** percorrer as seguintes 5 etapas sequenciais, sem atalhos ou inversão de ordem:

```
┌─────────────────────────────────┐
│ 1º Entrevista & Alinhamento     │ ──► /grill-with-docs (grilling + domain-modeling)
│    (GLOSSARY.md + docs/adr/)    │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 2º Especificação Formal         │ ──► /to-spec (.scratch/<slug>/spec.md)
│    (Seams de teste + labels)    │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 3º Decomposição em Tracer       │ ──► /to-tickets (.scratch/<slug>/issues/ + GitHub)
│    Bullets com Grafo de Bloqueio│
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 4º Implementação com TDD        │ ──► /implement-spec (TDD + Cláusulas Pétreas)
│    (Red-Green-Refactor)         │
└────────────────┬────────────────┘
                 │
                 ▼
┌─────────────────────────────────┐
│ 5º Revisão em Dois Eixos        │ ──► /code-review (Standards + Spec)
│    (Standards + Spec + Closes)  │
└─────────────────────────────────┘
```

---

## 1. Primeira Etapa: `/grill-with-docs` (Entrevista & Domínio)

- **Objetivo:** Confrontar premissas, investigar casos de borda, mapear impactos fiscais/legais (Portaria 671/2021) e de persistência (Event Sourcing / CQRS).
- **Habilidades Acionadas:**
  - `/grilling`: questionamentos implacáveis e focados sobre o que se quer construir, por que e como falhará.
  - `/domain-modeling`: captura sistemática dos termos e limites no `GLOSSARY.md` e decisões estruturadas em `docs/adr/ADR-XXX-<slug>.md`.
- **Regras Estritas:**
  - **Zero Código:** É proibido gerar arquivos de código (`.py`, `.html`, etc.) nesta etapa.
  - Perguntas direcionadas, avaliando impacto no core transacional e no banco de leitura.
- **Entregáveis:**
  - `GLOSSARY.md` atualizado com os novos termos de negócio.
  - Novo ADR criado ou ADR existente estendido sob `docs/adr/`.

---

## 2. Segunda Etapa: `/to-spec` (Especificação Técnica Formal)

- **Objetivo:** Sintetizar a entrevista e o conhecimento de código em uma especificação executável, sem reiniciar entrevistas.
- **Habilidades Acionadas:**
  - `/to-spec`: geração do template oficial contendo *Problem Statement*, *Solution*, *User Stories*, *Implementation Decisions*, *Testing Decisions* e *Out of Scope*.
- **Costuras de Teste (*Seams*):**
  - Mapear a quantidade mínima de costuras (*seams*) no nível mais alto possível (ex: endpoints FastAPI ou contratos de aplicação).
  - Validar as costuras explicitamente com o usuário.
- **Entregáveis:**
  - Arquivo de especificação salvo em `.scratch/<feature-slug>/spec.md`.
  - Triage label atribuída: `ready-for-agent`.

---

## 3. Terceira Etapa: `/to-tickets` (Decomposição em Tracer Bullets)

- **Objetivo:** Quebrar a especificação em fatias verticais completas (*tracer bullets*), cada uma percorrendo todas as camadas necessárias (banco/event store, serviço de domínio, rota/API, interface e teste).
- **Habilidades Acionadas:**
  - `/to-tickets`: geração de tickets com declaração explícita de dependências (`Blocked by:`).
- **Validação com o Usuário:**
  - Apresentar a lista com títulos, entregáveis e bloqueios para o usuário validar granularidade e ordem de precedência.
- **Entregáveis:**
  - Arquivos individuais por ticket em `.scratch/<feature-slug>/issues/<NN>-<slug>.md`.
  - Issues criadas no GitHub (`TASK-0XX`) via `tools/gh_issues.py create` vinculadas às dependências.

---

## 4. Quarta Etapa: `/implement-spec` (Implementação Guiada por Testes)

- **Objetivo:** Executar a construção do software iterando sobre a fronteira de tickets desbloqueados.
- **Habilidades Acionadas:**
  - `/implement-spec`: orquestração da implementação.
  - `/tdd`: ciclo Red-Green-Refactor rigoroso (escrever teste que falha, implementar o mínimo para passar, refatorar).
- **Guardrails Inegociáveis:**
  - **Compliance Portaria 671/2021:** Coleta livre e irrestrita sem retorno de HTTP 4xx por validações de jornada ou bloqueios no totem.
  - **Event Sourcing & CQRS (ADR-006):** Core transacional mutável via eventos imutáveis no `event_store` com concorrência otimista. Projeções apenas para leitura.
  - **Aesthetics Anti-AI Slop:** Tipografia Manrope/Fira Code, paleta Deep Oceanic Cyan e ausência de layouts genéricos.
- **Entregáveis:**
  - Código implementado com cobertura de testes unitários e de integração verdes.

---

## 5. Quinta Etapa: `/code-review` (Revisão em Dois Eixos)

- **Objetivo:** Garantir a qualidade absoluta antes de mesclar ou dar a tarefa como encerrada.
- **Habilidades Acionadas:**
  - `/code-review`: execução do diff `git diff <fixed-point>...HEAD`.
- **Eixos Avaliados:**
  1. **Standards (Padrões):**
     - Conformidade com `AGENTS.md` e `CODING_STANDARDS.md`.
     - Código livre de Fowler Smells (*Mysterious Name*, *Duplicated Code*, *Feature Envy*, *Data Clumps*, *Primitive Obsession*).
  2. **Spec (Conformidade):**
     - Checagem exaustiva de cada requisito e critério de aceitação definido na spec da etapa 2 e nos tickets da etapa 3.
- **Encerramento de Governança:**
  - Resolução de quaisquer pendências apontadas pelo review.
  - Commits formatados conforme as regras do repositório (`closes #XX`).
  - Execução de `python reset_ambiente.py` para garantir banco de homologação/demo limpo.
  - Fechamento da issue no GitHub via `python tools/gh_issues.py close <id>`.
