# Diretrizes de Projeto & Design (AGENTS.md)

## 1. Princípios Estéticos & Anti-"AI Slop" (`frontend_aesthetics`)

> Evite convergir para saídas genéricas, médias ou previsíveis ("on distribution"). No frontend, isso produz a estética "AI slop" que dilui a identidade do produto. Crie interfaces surpreendentes, refinadas, com alma e alta convicção estética.

### Anti-Padrões Proibidos (Nunca Utilizar)
- **Tipografia previsível / genérica:** Inter, Roboto, Open Sans, Lato, Arial e fontes padrão do sistema (`system-ui`, etc.).
- **Convergência previsível de IA:** Evitar depender sempre de `Space Grotesk` como muleta padrão. Pense fora da caixa e explore combinações memoráveis.
- **Gradientes clichê:** Gradientes roxo/magenta sobre fundo branco insípido.
- **Paletas tímidas ou pasteurizadas:** Cores espalhadas sem hierarquia clara.
- **Fundos planos e sem atmosfera:** Fundos sólidos cinza claro sem textura, profundidade ou contexto.

### Pilares de Design Adotados
1. **Tipografia Decisiva & Alto Contraste:**
   - Escolha famílias tipográficas expressivas, elegantes e contextuais.
   - **Display / Escultórica:** *Syne*, *Bricolage Grotesque*, *Newsreader*, *Playfair Display*, *Fraunces*, *Big Shoulders*.
   - **Interface / Telemetria:** *Chivo*, *Plus Jakarta Sans*, *Instrument Sans*, *Source Sans 3*, *IBM Plex family*.
   - **Monospace / Fiscal / Hashes:** *DM Mono*, *JetBrains Mono*, *Fira Code*, *Space Mono*.
   - Saltos de escala de 3x+ e contraste de peso real (ex: 200/300 contra 700/800).
2. **Cores & Tema com Identidade Forte:**
   - Cores dominantes com acentos cortantes e intencionais.
   - Inspiração em instrumentos de alta precisão, cronógrafos suíços, IDE themes e arquitetura modernista.
3. **Atmosfera & Profundidade nos Backgrounds:**
   - Não use fundos sólidos monótonos: sobreponha gradientes sutis em malha (*mesh radial gradients*), micro-grids de engenharia/coordenadas, ou texturas sutis que confiram materialidade ao software.
4. **Motion Coreografado (Staggered Reveals):**
   - Priorize CSS-only performático para transições de entrada orquestradas (`animation-delay` em cascata nos cards e tabelas).
   - Momentos de alto impacto (revelação da página, pulso do cronômetro, confirmação de hash criptográfico).

---

## 2. Identidade Visual de Kairós (Sistema de Ponto & Compliance Fiscal)

- **Conceito:** *Modern HR & Telemetry SaaS (Padrão de Coesão Tipográfica Inspirado na Plataforma Flit)* — navegação superior fluida (*Top Dynamic Action Bar* com relógio atômico ao vivo), tipografia unificada em **Manrope**, cartões de alta precisão (`rounded-3xl` / `rounded-2xl`), anéis de progresso (Donut SVG), gráficos executivos e suporte nativo a **Modo Claro e Modo Escuro Deep Oceanic Cyan**.
- **Display / Marca / Acentos:** `Manrope` (Google Fonts: 600, 700, 800 — geometria limpa, peso sólido e autoridade moderna)
- **Interface / Textos / Navegação:** `Manrope` (Google Fonts: 400, 500, 600 — coesão absoluta, alta legibilidade e números tabulares precisos)
- **Registros Fiscais / NSR / NTP / Hashes SHA-256:** `Fira Code` (Google Fonts: 400, 500, 600 — números tabulares e precisão técnica cirúrgica)
- **Paleta Dominante (Deep Oceanic Cyan):**
  - **Acento Primário:** Nordic Cyan (`#0284C7` / `#38BDF8` / `#0EA5E9`)
  - **Bases & Superfícies:** Deep Oceanic Midnight (`#0A101D`) / Canvas Claro (`#F8FAFC`) / Cards (`#FFFFFF` no claro, `#0D1524` e `#131E33` no escuro)
  - **Bordas & Estrutura:** Oceanic Border (`#1E2D44`) / Slate 200 (`#E2E8F0`)
  - **Semântica:** Soft Emerald (`#10B981`), Amber Muted (`#F59E0B`), Rose (`#F43F5E`)

---

## 3. Regra Obrigatória de Governança Git & GitHub Issues

> **REGRA INVIOLÁVEL PARA TODA IMPLEMENTAÇÃO:**
> 1. **Criação de Issue no GitHub:** Toda implementação de feature, ticket, redesign ou correção de bug **DEVE** ter uma Issue correspondente criada no repositório GitHub (`Varto-Kai/sistema-de-pontos`, ex: `TASK-0XX: <Título>`).
> 2. **Commit & Push Vinculado:** Todo commit e push de entrega deve referenciar explicitamente a(s) issue(s) no corpo ou título da mensagem (ex: `closes #XX`).
> 3. **Resolução no GitHub:** Ao concluir o push e validar os testes automatizados (mantendo o `pontos.db` limpo via `python reset_ambiente.py`), a Issue no GitHub **DEVE** ser marcada como `closed` / resolvida.

---

## 4. Cláusula Pétrea de Compliance Trabalhista (Portaria MTP nº 671/2021)

> **REGRA INVIOLÁVEL DE COLETA LIVRE E IRRESTRITA (Art. 74 e 80 da Portaria 671/2021 & .specify/spec.md):**
> 1. **Coleta Livre e Irrestrita:** O Registrador Eletrônico de Ponto por Programa (REP-P) **JAMAIS** pode bloquear, restringir, recusar ou condicionar a marcação de ponto do trabalhador (seja por horário, escala, atraso, excesso de batidas ou ausência de justificativa).
> 2. **Tratamento Diferenciado:** Atrasos, divergências de jornada e marcações anômalas devem ser **sempre gravados com sucesso (HTTP 200)** e sinalizados como ocorrências passivas (`alerta_auditoria` ou pendência no espelho/PTRP).
> 3. **Proibição de HTTP 4xx na Coleta por Regra de Negócio de Horário:** Nenhuma validação de tolerância ou atraso pode disparar `HTTP 422` ou `HTTP 400` que impeça o registro do ponto. Justificativas oferecidas pelo colaborador no ato da batida são voluntárias e tratadas no Domínio 3 (PTRP).

---

## 5. Regra Obrigatória de Desenvolvimento: Event Sourcing & CQRS no Core Transacional (Além do CRUD)

> **REGRA INVIOLÁVEL DE EVENT SOURCING (ADR-006 & Constituição Art. V):**
> 1. **Proibição de CRUD Mutável no Core:** É terminantemente proibido implementar operações de `UPDATE` ou `DELETE` como mecanismo de persistência de estado nas entidades do Core Transacional (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas`, `core/escalas`). Cadastros estáticos administrativos (`empresas`, `cargos`, `configuracoes_sistema`) permanecem em CRUD relacional direto.
> 2. **Streams Dedicadas como Fonte da Verdade:** Toda alteração de estado no core transacional deve emitir um `DomainEvent` imutável persistido em stream dedicada (`stream_id = f"{aggregate_type}-{id}"`) na tabela `event_store` com Optimistic Concurrency Control (`version`).
> 3. **Validação Estrita na Fonte da Verdade (Anti-Eventual Consistency):** Ao processar comandos de negócio, o estado do agregado DEVE ser carregado da sua Stream no Event Store (ou Snapshot + eventos incrementais). Nenhuma decisão crítica pode depender de tabelas de projeção de leitura.
> 4. **Projeções de Leitura e Replay:** Modelos de leitura são derivados dos eventos (CQRS). Recálculos retroativos devem utilizar Replay determinístico via motor de cálculo puro (`CalculationEngine`), e auditorias fiscais devem utilizar capacidades de *Time Travel*.

---

## 6. Fluxo Obrigatório de Desenvolvimento de Features (Feature Lifecycle Pipeline)

> **CLÁUSULA PÉTREA DE CICLO DE VIDA DE FEATURES:**
> Quando o usuário solicitar qualquer nova feature, funcionalidade, evolução de escopo ou alteração arquitetural, o agente **JAMAIS DEVE** pular etapas, assumir escopo sem alinhamento ou iniciar implementação de código diretamente.
> **ABSOLUTAMENTE TODA FEATURE DEVE SEGUIR ESTE PROCESSO EM 5 ETAPAS SEQUENCIAIS:**
>
> 1. **1º Passo — Entrevista & Alinhamento de Domínio (`/grill-with-docs`):**
>    - Ativar e executar a skill `/grill-with-docs` (combinando `/grilling` e `/domain-modeling`).
>    - Entrevistar o usuário incisivamente e sem rodeios para questionar premissas, mapear restrições, requisitos e casos de borda.
>    - Enquanto entrevista, registrar/atualizar novos termos e limites de contexto em `GLOSSARY.md` e criar/atualizar os Architecture Decision Records em `docs/adr/ADR-XXX-*.md`.
>    - *Regra estrita:* É terminantemente proibido escrever código de produção ou testes nesta etapa. O foco exclusivo é alinhamento conceitual, clareza arquitetural e documentação de domínio.
>
> 2. **2º Passo — Transformar o Resultado em Especificação (`/to-spec`):**
>    - Ativar e executar a skill `/to-spec`.
>    - Sem nova entrevista, sintetizar o que foi acordado na etapa 1 e o entendimento do codebase em uma especificação formal estruturada no padrão oficial do projeto (`.scratch/<feature-slug>/spec.md`).
>    - Mapear as costuras de teste (*seams*) no nível mais alto possível, validando-as com o usuário.
>    - Publicar a spec com a label de triagem `ready-for-agent` (no tracker local e no GitHub).
>
> 3. **3º Passo — Quebrar a Spec em Tracer Bullets com Grafo de Bloqueio (`/to-tickets`):**
>    - Ativar e executar a skill `/to-tickets`.
>    - Decompor a especificação em tickets verticais completos (*tracer bullets*: banco/schema, domínio, API, UI e testes), cada um declarando explicitamente suas dependências (`Blocked by:`).
>    - Questionar o usuário sobre a granularidade (fina/grossa) e validar se as dependências de bloqueio estão corretas, iterando até aprovação formal.
>    - Publicar os tickets aprovados em `.scratch/<feature-slug>/issues/<NN>-<slug>.md` e criar as respectivas issues no GitHub (`TASK-0XX`) via `tools/gh_issues.py`.
>
> 4. **4º Passo — Implementar a Spec Guiada por Testes (`/implement-spec`):**
>    - Ativar e executar a skill `/implement-spec`.
>    - Trabalhar a fronteira (*frontier*) do grafo de tickets (tickets com blockers zerados).
>    - Desenvolver rigorosamente via TDD (`/tdd` — Red-Green-Refactor) em branch de integração ou subagentes isolados.
>    - Respeitar todas as diretrizes do repositório: Coleta Livre e Irrestrita (§4), Event Sourcing/CQRS (§5), Governança Git (§3) e Padrões Estéticos Anti-AI Slop (§1 e §2).
>
> 5. **5º Passo — Revisão Rigorosa de Código em Dois Eixos (`/code-review`):**
>    - Ativar e executar a skill `/code-review` contra o ponto fixo (`git diff <fixed-point>...HEAD`).
>    - Avaliar o diff em dois eixos simultâneos:
>      - **Standards (Padrões):** conformidade com `AGENTS.md`, `CODING_STANDARDS.md`, Fowler code smells e padrões de arquitetura limpa.
>      - **Spec (Especificação):** conformidade estrita e sem desvios em relação à spec e aos critérios de aceitação de cada ticket.
>    - Resolver todos os problemas apontados pela revisão antes de finalizar.
>    - Realizar os commits referenciando as issues (`closes #XX`), executar `python reset_ambiente.py` para manter o banco limpo e fechar as issues no GitHub via `python tools/gh_issues.py close <id>`.

---

## Agent skills

### Feature lifecycle pipeline

Fluxo obrigatório em 5 etapas para absolutamente toda nova feature: 1º `/grill-with-docs` -> 2º `/to-spec` -> 3º `/to-tickets` -> 4º `/implement-spec` -> 5º `/code-review`. See `docs/agents/feature-lifecycle.md`.

### Issue tracker

Hybrid GitHub Issues (`Varto-Kai/sistema-de-pontos`) + Local markdown files in `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Canonical triage roles mapped in `docs/agents/triage-labels.md`.

### Domain docs

Single-context repo layout. See `docs/agents/domain.md`.

### QA & E2E Integration (SDD)

Especialista em QA, Testes Funcionais e Integração E2E com SDD como única fonte da verdade. See `docs/agents/qa-sdd-agent.md` and `.skills/engineering/qa-sdd/SKILL.md`.


