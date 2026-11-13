# Consolidated Review Report: Organizador Inteligente de Escalas & Motor de Decisão Operacional

* **Target Document:** `docs/designs/organizador-escalas-callcenter.md` (`Lines 1-571`)
* **Review Mode:** Uninterrupted Full Flow (Stages 5, 6, 7, 8, 9)
* **Date:** 2026-11-13
* **Synthesizer:** EGM Synthesizer Persona

---

## 1. Reviewer Status by Stage & Lens

| Stage | Reviewer Lens | Focus / Domain | Status |
| :--- | :--- | :--- | :--- |
| **Stage 5** (Initial Zoom Out) | `egm-zoom-out`, `egm-inventive-catalyst` | Simplicidade sistêmica, YAGNI, trilema operacional e TRIZ | **completed** |
| **Stage 6** (Comprehension) | `egm-comprehension` | Casos de borda da CLT, OJ 410 TST, Art. 66/386, clareza semântica | **completed** |
| **Stage 7** (Critic Review) | `egm-design`, `egm-structural`, `egm-style` | Event Sourcing (ADR-006), integridade DDL, tipografia e design system | **completed** |
| **Stage 8** (Intermediate Zoom Out) | `egm-zoom-out` | Acoplamento de componentes e escala em provedores de internet | **completed** |
| **Stage 9** (Implementation Readiness) | `egm-implementation-readiness`, `egm-codebase-details` | Enumeração de arquivos, viabilidade de execução e bateria de testes | **completed** |

---

## 2. Executive Summary & Severity Breakdown

* 🔴 **Blockers (Impeditivos Arquiteturais / Constitucionais):** 3
* 🟡 **Majors (Inconsistências Funcionais e de Domínio):** 4
* 🟢 **Nits (Refinamentos de Estilo e Higiene Técnica):** 3

O documento possui excelência de fundamentação jurídica (Art. 386 CLT, Lei 10.101/2000, OJ 410 SDI-1 TST, Art. 66 CLT e Portaria MTP 671/2021). No entanto, a transição para implementação requer a resolução mandatória de três bloqueadores fundamentais:
1. **Conformidade Constitucional com Event Sourcing & CQRS (ADR-006 & AGENTS.md):** O Core Transacional do Kairós veda terminantemente CRUD mutável com `UPDATE/DELETE`. O agregador de escalas deve gravar eventos imutáveis no `event_store` e projetar modelos de leitura (`escalas_planejadas`).
2. **Identidade Visual Kairós (AGENTS.md):** Eliminar fontes não padronizadas (`Syne`, `DM Mono`) e cores divergentes, padronizando estritamente em **Manrope** (display/interface) e **Fira Code** (dados tabulares e quórum) sobre a paleta **Deep Oceanic Cyan**.
3. **Trava Temporal no Motor de Folga Compensatória:** Impedir que o algoritmo aloque dias úteis retroativos já passados.

---

## 3. Prioritized Findings (Blockers ➔ Majors ➔ Nits)

### 🔴 BLOCKERS

#### [BLK-01] Violação da Regra Pétrea de Event Sourcing & CQRS no Core Transacional (ADR-006 & AGENTS.md Regra 5)
* **Lentes:** `egm-design`, `egm-zoom-out`
* **Escopo Afetado:** Linhas 128-134, 165-216, 446-452, 470-473
* **Descrição:** O design descreve persistência transacional direta via modelo CRUD com `UPDATE solicitacoes_escala SET status='APROVADO'` e `INSERT/UPDATE escalas_planejadas`. Isso atrita com a Regra 5 do `AGENTS.md` e a Cláusula V da Constituição do Kairós, que estabelece que todo o Core Transacional (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas`, `core/escalas`) deve operar com Event Sourcing imutável sobre o `event_store`.
* **Ação Corretiva:**
  1. A Fonte da Verdade deve ser uma stream dedicada no `event_store`: `stream_id = f"escala-{colaborador_id}"` e `stream_id = f"solicitacao-{id}"`.
  2. A homologação de trocas e plantões emergenciais emite Domain Events tipados: `SolicitacaoEscalaSubmetida`, `SolicitacaoEscalaHomologada`, `PlantaoEmergencialAlocado`.
  3. As tabelas `escalas_planejadas` e `solicitacoes_escala` operam como **Projeções de Leitura (CQRS)** alimentadas pelos eventos, garantindo capacidades de *Replay* e *Time Travel* para perícias trabalhistas.

#### [BLK-02] Violação do Design System Kairós & Identidade Visual (AGENTS.md Regras 1 & 2)
* **Lentes:** `egm-style`, `egm-design`
* **Escopo Afetado:** Linhas 394, 504-505
* **Descrição:** O documento cita fontes proibidas (`Syne` para títulos, `DM Mono` para contadores de quórum) e cores divergentes (`Royal Blue #141CC9`, `Emerald Mint #46C655`, `GBSN Orange #FF4800`).
* **Ação Corretiva:**
  1. Substituir a tipografia por **Manrope** (Google Fonts: 400 a 800 para display, interface e navegação) e **Fira Code** (Google Fonts: 400 a 600 para contadores de quórum e telemetria tabular).
  2. Alinhar a paleta com o tema oficial **Deep Oceanic Cyan**:
     * Acento Primário: Nordic Cyan (`#0284C7` / `#38BDF8` / `#0EA5E9`)
     * Superfícies: Deep Oceanic Midnight (`#0A101D`) / Canvas Claro (`#F8FAFC`) / Cards (`#0D1524`, `#131E33`)
     * Semântica: Soft Emerald (`#10B981` para quórum pleno), Amber Muted (`#F59E0B` para margem exata), Rose (`#F43F5E` com pulso para déficit crítico).

#### [BLK-03] Impossibilidade Temporal no Algoritmo de Sugestão de Folga Compensatória
* **Lentes:** `egm-comprehension`, `egm-implementation-readiness`
* **Escopo Afetado:** Linhas 51-60, 280-320
* **Descrição:** O método `sugerir_dia_folga_compensatoria` itera pelos 6 dias da semana civil (segunda a sábado) a partir de `dt_dom - timedelta(days=6)` sem validar se o dia já passou em relação à data atual (`hoje`). Em solicitações feitas na quinta-feira, o algoritmo pode sugerir folga retroativa para a quarta-feira passada.
* **Ação Corretiva:**
  Inserir trava temporal determinística:
  ```python
  hoje = datetime.now().date()
  if dia_atual <= hoje:
      continue  # Não permite alocação de folga compensatória em data passada
  ```
  Caso não haja dia útil futuro na semana civil, o motor sinaliza a impossibilidade de compensação prévia, encaminhando a folga para a segunda-feira subsequente imediata (obedecendo a OJ 410 TST) ou registrando a dobra legal (Súmula 146 TST).

---

### 🟡 MAJOR ISSUES

#### [MAJ-01] Ambiguidade em Turnos Noturnos que Cruzam a Meia-Noite (Art. 66 CLT & OJ 410 TST)
* **Lentes:** `egm-zoom-out`, `egm-design`
* **Escopo Afetado:** Linhas 152-155, 185, 267-276
* **Descrição:** Turnos como 'Madrugada' (ex: 23:00 às 07:00) cruzam a meia-noite civil. Vincular a escala exclusivamente a `data TEXT NOT NULL` com `UNIQUE (colaborador_id, data)` impede o cômputo milimétrico de 11h de descanso quando a jornada seguinte inicia no mesmo dia civil da saída.
* **Ação Corretiva:** Especificar que os modelos de escala armazenam timestamps completos em ISO-8601 (`inicio_previsto` e `fim_previsto`), garantindo cálculo exato de horas entre `fim_previsto` do turno $T_n$ e `inicio_previsto` do turno $T_{n+1}$.

#### [MAJ-02] Status do Documento Prematuro no Cabeçalho
* **Lentes:** `egm-structural`
* **Escopo Afetado:** Linha 4
* **Descrição:** O cabeçalho declara `Status: Approved (Stage 9 Implementation Readiness Complete)` enquanto o documento ainda estava em auditoria.
* **Ação Corretiva:** Atualizar para `Status: In Review (Stage 5-9 Full Flow Review)` até a homologação final.

#### [MAJ-03] Migração Idempotente de Gênero com Risco de Default Incorreto
* **Lentes:** `egm-comprehension`, `egm-structural`
* **Escopo Afetado:** Linhas 145, 248-254, 430
* **Descrição:** A coluna `genero VARCHAR(1) DEFAULT 'M'` classifica automaticamente todas as colaboradoras preexistentes como masculinas, desativando silenciosamente o Art. 386 da CLT.
* **Ação Corretiva:** Definir `genero VARCHAR(1) DEFAULT NULL`. Se `genero IS NULL` e `regra_escala_dominical == 'AUTO'`, o motor adota o regime mais restritivo (escala quinzenal) ou emite pendência cadastral administrativa.

#### [MAJ-04] Integração de Evento Passivo no PTRP para Batida em Folga Compensatória
* **Lentes:** `egm-design`, `egm-codebase-details`
* **Escopo Afetado:** Linhas 70-77, 437-439
* **Descrição:** O comparecimento em dia de folga compensatória planejada necessita de um evento explícito no domínio PTRP.
* **Ação Corretiva:** Formalizar o evento `FolgaCompensatoriaInvalidadaPorComparecimento` emitido pelo agregado PTRP quando uma batida coincide com data de `FOLGA_COMPENSATORIA`, gerando pendência no espelho mensal para quitação de 100% ou reagendamento.

---

### 🟢 NITS

#### [NIT-01] Assinatura e Lógica de Métodos Auxiliares não Detalhadas
* **Lentes:** `egm-style`, `egm-implementation-readiness`
* **Ação Corretiva:** Incluir as assinaturas e blocos de código dos métodos estáticos `_contar_dias_consecutivos` e `_validar_interjornada_11h` no documento.

#### [NIT-02] Imports Ausentes no Snippet de Código do Motor
* **Lentes:** `egm-style`
* **Ação Corretiva:** Adicionar `from datetime import datetime, timedelta, date` no início do snippet Python.

#### [NIT-03] Índice e Chave Estrangeira Ausentes para `solicitacao_origem_id`
* **Lentes:** `egm-structural`
* **Ação Corretiva:** Adicionar `FOREIGN KEY(solicitacao_origem_id) REFERENCES solicitacoes_escala(id) ON DELETE SET NULL` e o respectivo índice na tabela `escalas_planejadas`.

---

## 4. Traceability Matrix

| Requisito / Goal | Componente / Arquivo | Cenário de Teste / CUJ | Status de Conformidade |
| :--- | :--- | :--- | :--- |
| **G1** (Persistência Diária) | `backend/database.py`, `backend/core/events.py` | CUJ 1 | 🔴 **Requer Event Sourcing (Blocker 1)** |
| **G2** (Motor CLT/TST) | `backend/domains/escalas.py` | CUJ 1, CUJ 2, Testes 1-4 | 🟡 **Ajustar Turnos Noturnos (Major 1)** |
| **G3** (Folga Compensatória) | `backend/domains/escalas.py` | CUJ 1, Teste 5 | 🔴 **Corrigir Filtro Temporal (Blocker 3)** |
| **G4** (Heatmap Visual) | `frontend/src/features/escalas/` | Visual Inspection | 🔴 **Alinhar Manrope/Fira Code (Blocker 2)** |
| **G5** (Tooltips Jurídicos) | `frontend/src/features/escalas/LegalTooltip.tsx`| CUJ 1 | 🟢 **Conforme** |
| **G6** (Cobertura Emergencial)| `frontend/src/features/escalas/EmergenciaModal.tsx`| CUJ 2 | 🟢 **Conforme** |
| **G7** (Portaria 671 HTTP 200)| `backend/domains/ptrp.py`, `backend/routers/coleta.py`| CUJ 3 | 🟡 **Definir Evento PTRP (Major 4)** |
