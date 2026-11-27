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

- **Conceito:** *Cockpit Editorial — Papel & Selo* — navegação superior fluida (*Top Dynamic Action Bar* com relógio atômico ao vivo), base quente de papel e tinta (não vidro), hairlines de 1px sem sombras pesadas, cartões de precisão (`rounded-[20px]` / `rounded-3xl`), botões `pill`, anéis de progresso (Donut SVG), gráficos executivos e suporte nativo a **Modo Claro (Papel) e Modo Escuro (Tinta)**.
- **Justificativa da Evolução:** Substituição do *Deep Oceanic Cyan* (que reprovava WCAG AA como cor de texto em `#0284C7` sobre `#F8FAFC` com 3,92:1 e convergia para o clichê de SaaS de RH) e adoção da família corporativa de alta precisão (`IBM Plex Sans` + `IBM Plex Mono`).
- **Display / Marca / Interface:** `IBM Plex Sans` (Google Fonts: 400, 500, 600, 700 — hierarquia clara entre texto comum, subtítulos e títulos; peso 700 reservado ao tile da marca e `.t-display-xl`).
- **Registros Fiscais / NSR / NTP / Hashes SHA-256 / Labels:** `IBM Plex Mono` (Google Fonts: 400, 500, 600 — números tabulares e distinção estrita entre `0` e `O`).
- **Paleta Dominante (Papel & Selo):**
  - **Modo Claro (Papel):** Fundo `#F4F1EA` · Superfície `#FBFAF6` · Card `#FFFFFF` · Tinta `#14150F` · Secundário `#5F6157` · Borda `#DFDACD` · Acento/CTA `#17352A` (verde-tinta estrutural) · **Selo de Verificação:** `#C2410C` (vermelhão exclusivo de comprovação/assinatura/cadeia íntegra; nunca estado ou CTA)
  - **Modo Escuro (Tinta):** Fundo `#0E100D` · Superfície `#161913` · Card `#1C201A` · Tinta `#F2F0E8` · Secundário `#9A9C90` · Borda `#2A2E26` · Acento `#A8D8BE` · CTA `#F2F0E8` sobre `#0E100D` · **Selo de Verificação:** `#FF6B35`
  - **Semântica & Gráficos:** Ok `#2F7D4F` (`#5FBF8A` dark), Aviso `#8A6D00` (`#E5B84B` dark), Perigo `#BE123C` (`#FB7185` dark), Info/Noturno `#3F6E8C` (`#7FA3B8` dark). Proibido violeta/índigo em `--chart-*`.

---

## 3. Regra Obrigatória de Governança Git & GitHub Issues

> **REGRA INVIOLÁVEL PARA TODA IMPLEMENTAÇÃO:**
> 1. **Criação de Issue no GitHub:** Toda implementação de feature, ticket, redesign ou correção de bug **DEVE** ter uma Issue correspondente criada no repositório GitHub (`Varto-Kai/sistema-de-pontos`, ex: `TASK-0XX: <Título>`).
> 2. **Commit & Push Vinculado:** Todo commit e push de entrega deve referenciar explicitamente a(s) issue(s) no corpo ou título da mensagem (ex: `closes #XX`).
> 3. **Resolução no GitHub:** Ao concluir o push e validar os testes automatizados (mantendo o banco local `kairos_ponto` limpo via `python reset_ambiente.py`), a Issue no GitHub **DEVE** ser marcada como `closed` / resolvida.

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

## Agent skills

### Issue tracker

Hybrid GitHub Issues (`Varto-Kai/sistema-de-pontos`) + Local markdown files in `.scratch/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Canonical triage roles mapped in `docs/agents/triage-labels.md`.

### Domain docs

Single-context repo layout. See `docs/agents/domain.md`.

### QA & E2E Integration (SDD)

Especialista em QA, Testes Funcionais e Integração E2E com SDD como única fonte da verdade. See `docs/agents/qa-sdd-agent.md` and `.agents/skills/qa-sdd/SKILL.md`.


