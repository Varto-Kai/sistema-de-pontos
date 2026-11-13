# Organizador Inteligente de Escalas & Motor de Decisão Operacional (Call Center / Provedor)

* **Author:** Victor Lacerda (@Varto-Kai)
* **Date:** 2026-11-13
* **Status:** Finalized Concept Brief (Ready for Handoff)

---

## Overview

O **Organizador Inteligente de Escalas & Motor de Decisão Operacional** automatiza o planejamento e a gestão de escalas de suporte técnico e call center para provedores de internet (ISPs). O sistema substitui o controle manual em planilhas por um motor determinístico integrado ao Kairós (REP-P e PTRP) que audita a capacidade operacional da equipe (quórum fixo por turno), cumpre as regras trabalhistas da CLT e da jurisprudência do TST, e apoia a tomada de decisão do supervisor em solicitações de folga planejadas e ausências emergenciais.

A solução opera com jornada padrão de 44 horas semanais (segunda a sexta de 8h + sábado de 4h regulares), contemplando sábados de 8h (com 4h excedentes compensadas), revezamento dominical diferenciado por gênero e concessão obrigatória da folga compensatória na mesma semana civil.

---

## Analysis (Multi-Lens Synthesized Findings)

A avaliação multi-lente (arquitetura, conformidade jurídica, integridade de dados, ergonomia operacional e TRIZ) identificou os seguintes pontos críticos e resoluções:

### 1. Riscos Críticos & Bloqueadores de Domínio (Blockers)

1. **Ausência de Atributo de Gênero no Cadastro de Colaboradores (`[BLK-01]`):**
   * *Diagnóstico:* A CLT (Art. 386) impõe escala quinzenal estrita para mulheres (1 domingo trabalhado : 1 domingo de folga), tese pacificada pelo STF (Tema 1024). Para homens, o limite é de até 3 domingos trabalhados no mês (Lei 10.101/2000). O schema atual da tabela `colaboradores` não armazena gênero.
   * *Resolução:* Adicionar via migração idempotente na tabela `colaboradores` os campos `genero VARCHAR(1) DEFAULT 'M'` e `regra_escala_dominical TEXT DEFAULT 'AUTO'` (`QUINZENAL_ESTRITA`, `MENSAL_LEI_10101`, `ISENTO`).

2. **Risco de Condenação por Violação da OJ 410 do TST (`[BLK-02]`):**
   * *Diagnóstico:* Se um colaborador trabalhar de segunda a sábado (6 dias), for escalado no domingo (7º dia) e tiver sua folga compensatória alocada apenas na quarta-feira seguinte, a empresa viola a OJ 410 da SDI-1 do TST (concessão de DSR após o 7º dia consecutivo de trabalho acarreta pagamento de todo o período em dobro).
   * *Resolução:* O motor de elegibilidade impõe a invariante matemática:
     $$\text{Dias Consecutivos de Trabalho} \le 6$$
     Caso a escala no domingo resulte em mais de 6 dias contínuos sem repouso, o motor desqualifica o substituto ou exige que a folga compensatória seja pré-alocada no sábado (véspera) ou na segunda-feira imediatamente subsequente.

3. **Concorrência e Dupla Alocação de Escala (`[BLK-03]`):**
   * *Diagnóstico:* Em centrais com múltiplos supervisores de turno, a aprovação simultânea de duas solicitações pode alocar o mesmo colaborador para o mesmo turno ou deixar postos descobertos.
   * *Resolução:* Implementação de trava única no banco (`CONSTRAINT uq_escala_colab_data UNIQUE (colaborador_id, data)`) e bloqueio transacional pessimista (`SELECT FOR UPDATE` no PostgreSQL ou lock de processo no SQLite) durante a homologação.

### 2. Diretrizes de Operação e Compliance Fiscal (Major Issues)

1. **Cláusula Pétrea da Portaria MTP nº 671/2021 na Folga Compensatória (`[MAJ-01]`):**
   * Se um colaborador comparecer e bater o ponto em um dia planejado como `FOLGA_COMPENSATORIA`, o REP-P **nunca** rejeita a batida. A marcação é aceita com HTTP 200, gerando NSR sequencial e hash SHA-256. No PTRP, é sinalizado o evento passivo `alerta_auditoria = 'BATIDA_EM_FOLGA_COMPENSATORIA'` para que o supervisor remarque a folga ou liquide como hora extra a 100%.
2. **Reconciliação Automática de Atestados Médicos Retroativos (`[MAJ-04]`):**
   * Se o plantonista do domingo apresentar atestado médico na segunda-feira abonando a ausência, o motor cancela automaticamente a `FOLGA_COMPENSATORIA` que estava agendada na semana, restaurando o dia útil e evitando folga em dobro.
3. **Ergonomia Visual sem Fadiga & Tooltips de Fundamentação Legal (`[MAJ-03]`):**
   * Visualização da escala através de um calendário matricial de alta densidade informativa:
     * Tipografia: `Syne` para totalizadores executivos, `DM Mono` para índices de quórum (`4/4`, `2/4 ⚠️`), e `Chivo`/`Plus Jakarta Sans` para tabelas.
     * Paleta instrumental: Mint Emerald (`#46C655`) para quórum pleno; Royal Blue (`#141CC9`) para margem exata; GBSN Orange (`#FF4800`) com pulso para déficit crítico.
     * **Tooltips de Leis (Hover Cards):** Pequeno ícone de ajuda/interrogação (`?`) em cada badge de regra e validação de candidato (ex: `CLT Art. 386`, `OJ 410 TST`, `CLT Art. 66`, `Lei 10.101/2000`). Ao passar o mouse, exibe um micro-card com o texto literal da legislação e a justificativa jurídica do bloqueio ou recomendação, trazendo transparência para o supervisor e segurança nas justificativas aos colaboradores.

### 3. Resoluções Inventivas TRIZ

* **Mercado Voluntário Pré-Qualificado (Princípio 10 - Ação Prévia):** O colaborador pode sinalizar interesse em trocar um turno diretamente no app. O motor pré-filtra apenas os colegas cuja troca mantém conformidade 100% com CLT e quórum do turno. Quando o colega aceita, o supervisor homologa em 1 clique.
* **Índice de Equidade Global de Fim de Semana em 90 Dias (Princípio 2 - Separação):** Para evitar sensação de iniquidade na equipe devido à escala quinzenal das mulheres (Art. 386), o algoritmo balanceia sábados livres e folgas em feriados ao longo de uma janela deslizante de 90 dias entre os atendentes homens.

---

## Goals vs. Non-Goals

### In-Scope Goals
* **Modelagem e Persistência de Turnos e Escalas:** Criação das tabelas `turnos_trabalho`, `escalas_planejadas` e `solicitacoes_escala`.
* **Motor de Elegibilidade Determinístico:** Algoritmo puro de validação das restrições do Art. 66 (11h), Art. 67 (DSR em até 6 dias), Art. 386 (revezamento quinzenal de mulheres) e Lei 10.101/2000 (máximo 3 domingos/mês para homens).
* **Alocação Inteligente de Folga Compensatória:** Sugestão automática do dia útil da mesma semana com maior sobra de quórum.
* **Calendário Visual de Capacidade e Drawer de Decisão:** Interface interativa para visualização de déficit de quórum e homologação rápida pelo supervisor.
* **Tooltips Legais Interativos:** Micro-cards explicativos ao passar o mouse sobre badges com a fundamentação da CLT e TST.
* **Modo de Cobertura Emergencial:** Filtro instantâneo de substitutos para faltas e atestados de última hora.

### Out-of-Scope Non-Goals
* **Escala Autônoma por Algoritmos Genéticos / IA Generativa:** A montagem de escala mantém-se sob templates determinísticos configurados pela liderança.
* **Cálculo Financeiro de Folha e Salários:** Mantido no backlog devido a restrições de sigilo salarial e RBAC.
* **Trocas P2P sem Homologação:** Nenhuma escala é alterada sem aprovação expressa do supervisor.

---

## Alternatives Weighed

1. **Permuta Livre P2P Direta entre Colaboradores:**
   * *Rejeitado pelo autor:* Em centrais de suporte, a troca direta sem validação centralizada gera desfalque de quórum nos horários de pico e passivo de horas extras não autorizadas.
2. **Dashboard de Custo Financeiro em Tempo Real como Fase 1:**
   * *Rejeitado pelo autor nesta etapa:* Exigiria inclusão de dados salariais nominais no schema, gerando atrito com políticas de privacidade e governança salarial da liderança de campo.
3. **Compensação de Domingo Fora da Mesma Semana Civil:**
   * *Rejeitado pela legislação trabalhista:* Conceder folga compensatória em semana diversa do domingo trabalhado gera obrigatoriedade de pagamento em dobro (Súmula 146 TST e Lei 605/49).

---

## Key Decisions & Staging for Next Steps

### Decisões de Arquitetura Fixadas
1. **Contrato de Carga Horária:** 44h semanais (40h semana + 4h sábado). Sábado trabalhado com 8h gera 4h de compensação vinculada ao parâmetro da empresa.
2. **Invariante Operacional OJ 410 TST:** Nenhum atendente pode ultrapassar 6 dias contínuos de trabalho sem repouso semanal.
3. **Migração de Schema:** Adicionar coluna `genero` e `regra_escala_dominical` em `colaboradores`.
4. **Tooltips Jurídicos nos Badges:** Exibição da fundamentação legal sob hover.

### Etapas de Implementação
* **Etapa 1:** DDL das tabelas de escalas e migração de `colaboradores` em `backend/database.py`.
* **Etapa 2:** Motor puro de regras em `backend/domains/escalas.py` com bateria de testes unitários (`tests/unit/test_escalas.py`).
* **Etapa 3:** Endpoints FastAPI em `backend/routers/escalas.py` protegidos por RBAC (`gestor` / `admin`).
* **Etapa 4:** Componentes de Heatmap, Drawer de Decisão e Tooltips de Leis em `frontend/src/features/escalas/`.
