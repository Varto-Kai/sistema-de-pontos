# Ciclo de Vida do Software & Governança SDD

> **Framework:** Spec-Driven Development (SDD) integrado à Engenharia de Software Clássica  
> **Status:** Ativo e Mandatório em todo o ciclo de vida

---

## 1. Mapeamento do Ciclo de Vida de Software (SDLC) para o Ciclo SDD

O desenvolvimento não inicia com código, mas sim com a formalização sistemática dos requisitos e arquitetura:

```mermaid
flowchart TD
    A["1. Requisitos & Domínio<br/>(Eng. de Requisitos)"] --> B["2. Especificação Formal<br/>(Etapa 2: spec.md)"]
    B --> C{"3. Clarificação & Validação<br/>(🔒 Portão 1: /grill-me)"}
    C -- "Aprovado" --> D["4. Design de Arquitetura<br/>(Etapa 4: plan.md & ADRs)"]
    D --> E["5. Decomposição de Tarefas<br/>(Etapa 5: tasks.md)"]
    E --> F{"6. Análise Cruzada de Riscos<br/>(🔒 Portão 2: /speckit-analyze)"}
    F -- "Zero Contradições" --> G["7. Implementação & Testes TDD<br/>(Etapa 7: implement & converge)"]
    G --> H["8. Verificação & Release<br/>(Commit Git & CI/CD)"]
```

---

## 2. Detalhamento de Cada Fase

### Fase 1: Engenharia de Requisitos & Especificação (`spec.md`)
- **Objetivo:** Definir **O QUE** e **POR QUE** construir sob a ótica do usuário e das leis trabalhistas brasileiras.
- **Artefatos:** `specs/NNN-feature/spec.md`.
- **Conteúdo Obrigatório:**
  - Histórias de usuário priorizadas (`P1`, `P2`).
  - Requisitos Funcionais atômicos e numerados (`RF-001`, `RF-002`...).
  - Casos de Borda e Erros previstos (`EC-001`, `EC-002`...).
  - O que está **Fora do Escopo (Non-Goals)**.

### Fase 2: Clarificação de Requisitos — 🔒 Portão 1 (`/grill-me`)
- **Objetivo:** Eliminar qualquer ambiguidade ou suposição não testada.
- **Como funciona:** O agente entrevista o desenvolvedor/arquiteto usando `ask_question`, gravando as decisões de volta no `spec.md`.
- **Critério de Saída:** Zero perguntas abertas e aprovação humana explícita.

### Fase 3: Design de Arquitetura & Plano Técnico (`plan.md` + ADRs)
- **Objetivo:** Definir **COMO** implementar respeitando a Constituição e as ADRs.
- **Artefatos:** `specs/NNN-feature/plan.md` e `docs/adr/ADR-XXX.md`.
- **Conteúdo Obrigatório:**
  - Padrão arquitetural (Monólito Modular).
  - Contratos de dados (Pydantic models / rotas FastAPI).
  - Diagrama de sequência ou fluxo de dados.
  - Mitigações de segurança, LGPD e limites transacionais.

### Fase 4: Decomposição de Tarefas (`tasks.md`)
- **Objetivo:** Dividir o plano em micro-etapas de execução rastreáveis.
- **Critério:** Cada tarefa deve ter critério claro de "Pronto" (*Definition of Done*) e ser estritamente atômica.

### Fase 5: Análise Cruzada — 🔒 Portão 2
- **Objetivo:** Verificação estática cruzada entre `spec.md`, `plan.md` e `tasks.md`.
- **Critério de Saída:** Nenhuma contradição encontrada, nenhuma tarefa órfã e nenhum risco de regressão não mitigado.

### Fase 6: Implementação & Testes Automatizados (TDD / Convergência)
- **Objetivo:** Codificar a funcionalidade guiado por testes unitários e de integração.
- **Regra:** Nenhum código sobe sem o respectivo teste cobrindo o caminho feliz e os casos de borda (`EC-xxx`).

### Fase 7: Fechamento, Release e Versionamento
- **Objetivo:** Registrar o incremento no Git com commits semânticos (*Conventional Commits*) e atualizar o repositório remoto.
