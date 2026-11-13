# Organizador Inteligente de Escalas & Motor de Decisão Operacional (Call Center / Provedor)

* **Author:** Victor Lacerda (@Varto-Kai)
* **Status:** Approved (Remediated & Compliant with ADR-006 / Review Stages 5-9)
* **Date:** 2026-11-13

--------------------------------------------------------------------------------

## Overview

O **Organizador Inteligente de Escalas & Motor de Decisão Operacional** automatiza o planejamento e a gestão de escalas de suporte técnico e call center para provedores de internet (ISPs). O sistema substitui o controle manual e fragmentado em planilhas por um motor de decisão determinístico integrado nativamente ao ecossistema Kairós (REP-P, PTRP e Event Store). 

A solução opera estritamente sob a arquitetura **Event Sourcing & CQRS** (ADR-006 e Cláusula V da Constituição): toda alteração de estado na escala e nas solicitações de troca emite um evento de domínio imutável persistido na stream do `event_store` com controle de concorrência otimista (OCC), projetando modelos de leitura especializados (`escalas_planejadas` e `solicitacoes_escala`) para consultas rápidas.

O motor audita continuamente a capacidade operacional da equipe frente a metas fixas de quórum por turno, aplica as regras da CLT e jurisprudência do TST (Art. 386 para mulheres, Lei 10.101/2000 para homens, intervalo interjornada de 11h do Art. 66 e a trava de descanso em até 6 dias da OJ 410 da SDI-1 do TST), apoia o supervisor na triagem de solicitações e aloca automaticamente a folga compensatória na mesma semana civil através de um calendário visual de capacidade no Design System Deep Oceanic Cyan.

## The Problem

A gestão de escalas de suporte técnico e atendimento 24/7 em provedores de internet representa um dos maiores detratores de produtividade dos supervisores operacionais e uma fonte crítica de passivos trabalhistas:

1. **Sobrecarga Cognitiva e Decisória do Supervisor:** Supervisores de call center gastam horas semanais calculando manualmente escalas em planilhas externas para balancear jornadas de 44 horas semanais, folgas compensatórias de domingos e feriados, e o expediente estendido de sábados com 8 horas.
2. **Complexidade Regulatória e Risco Jurídico (CLT & TST):** O supervisor precisa cruzar mentalmente regras assimétricas da legislação trabalhista:
   * **Revezamento Dominical de Mulheres (Art. 386 da CLT / Tema 1024 STF):** Escala quinzenal estrita (1 domingo trabalhado seguido obrigatoriamente por 1 domingo de folga).
   * **Revezamento Dominical de Homens (Lei 10.101/2000 / Lei 605/49):** Máximo de 3 domingos trabalhados no mês, com pelo menos 1 folga dominical obrigatória.
   * **Descanso Semanal Contínuo (OJ 410 da SDI-1 do TST):** Proibição de trabalho por mais de 6 dias consecutivos sem folga semanal remunerada (a concessão de folga no 7º dia ou posterior obriga o pagamento de todo o período em dobro).
   * **Descanso Interjornada de 11 Horas (Art. 66 da CLT):** Intervalo mínimo inegociável entre o encerramento de uma jornada e o início da seguinte, inclusive em turnos noturnos que cruzam a meia-noite.
3. **Ausência de Modelo de Escala Dinâmica e Auditável no Kairós:** O schema atual da tabela `colaboradores` armazena horários fixos (`escala_tipo = '5x2'`, `horario_entrada = '08:00'`). Não existe persistência por eventos de agenda diária de turnos planejados, impossibilitando a gestão de folgas móveis, rodízio, Time Travel forense e remanejamento atômico no PTRP.
4. **Vulnerabilidade a Desfalques de Quórum:** Ausências imprevistas (faltas e atestados de última hora) geram pânico operacional, levando a convocações emergenciais que violam o intervalo de 11h ou sobrecarregam os mesmos operadores repetidamente.

## Goals

* **G1 (Event Sourcing & Projeções CQRS para Escalas):** Persistir toda mutação de escala e solicitação de troca como eventos de domínio imutáveis (`SolicitacaoEscalaSubmetida`, `SolicitacaoEscalaHomologada`, `EscalaDiariaAtribuida`, `FolgaCompensatoriaAgendada`, `PlantaoEmergencialAlocado`) em streams dedicadas no `event_store`, mantendo `escalas_planejadas` e `solicitacoes_escala` como projeções de leitura CQRS e `turnos_trabalho` como cadastro administrativo estático.
* **G2 (Motor Determinístico de Elegibilidade CLT & TST):** Implementar um motor de domínio puro em Python que valida automaticamente e rejeita substituições que infrinjam os Arts. 66, 67, 386 da CLT, a Lei 10.101/2000 e a OJ 410 do TST, com suporte a turnos noturnos que cruzam a meia-noite via timestamps ISO-8601 e proteção afirmativa quando o gênero do colaborador não estiver preenchido (`NULL`).
* **G3 (Alocação Inteligente de Folga Compensatória na Mesma Semana):** Sugerir automaticamente para o substituto o dia útil **futuro** da mesma semana civil com maior margem de quórum excedente (bloqueando sugestões no passado), prevenindo passivo de dobra salarial (Súmula 146 TST).
* **G4 (Calendário Visual de Capacidade no Design System Kairós):** Fornecer interface em React 19 utilizando exclusivamente tipografia `Manrope` e `Fira Code` sobre a paleta *Deep Oceanic Cyan*, com heatmap semafórico de cobertura por turno e drawer lateral de triagem com homologação em 1 clique.
* **G5 (Tooltips de Fundamentação Jurídica em Hover):** Exibir micro-cards contextuais com o texto da lei ao passar o mouse sobre cada badge ou restrição, garantindo transparência ao supervisor e aos operadores.
* **G6 (Modo de Cobertura Emergencial de Quórum):** Permitir a busca instantânea de substitutos aptos para ausências de última hora, filtrando estritamente quem cumpre o descanso de 11h.
* **G7 (Inviolabilidade da Portaria MTP nº 671/2021):** Assegurar que batidas de ponto em dias de folga compensatória planejada sejam registradas com sucesso (HTTP 200, NSR sequencial e hash SHA-256), emitindo o evento de domínio `FolgaCompensatoriaInvalidadaPorComparecimento` no PTRP para tratamento passivo.

## Non-Goals

* **NG1 (Geração de Escalas por Algoritmos Genéticos ou IA Generativa):** A escala base segue templates determinísticos e horários contratuais configurados pela gestão.
* **NG2 (Negociação P2P Desregulada sem Aprovação do Supervisor):** Nenhuma alteração de escala entra em vigor sem a homologação formal do supervisor responsável.
* **NG3 (Cálculo Financeiro de Salários e Folha Líquida):** O cálculo financeiro de custos e valores nominais permanece fora de escopo nesta fase devido a requisitos de sigilo salarial e RBAC.
* **NG4 (Compensação em Semana Diferente do Domingo Trabalhado):** O sistema não permitirá agendamento de folga compensatória de domingo fora da semana civil correspondente, eliminando o risco da Súmula 146 do TST.

## Open Questions

*Nenhuma pergunta em aberto no momento. Todos os parâmetros de jornada (44h, sábados de 8h, revezamento de domingos, quórum por turno, timestamps noturnos, Event Sourcing e prazos de antecedência de 48h-72h) foram resolvidos e alinhados.*

## Critical User Journeys (CUJs)

### CUJ 1: Solicitação Planejada de Folga Dominical com Alocação Automática de Folga Compensatória
* **Given**: O atendente João está escalado para trabalhar no próximo domingo (Turno Manhã, quórum mínimo: 4 atendentes) e hoje é quarta-feira.
* **When**: João submete uma solicitação de folga para o domingo com 96h de antecedência pelo app Kairós.
* **Then**: 
  1. O agregado `SolicitacaoEscalaAggregate` emite o evento `SolicitacaoEscalaSubmetida` na stream `solicitacao-{id}` no `event_store`, e o projetor popula a tabela de leitura `solicitacoes_escala`.
  2. O sistema detecta que o Turno Manhã ficaria com 3 atendentes (déficit de 1 posto).
  3. O motor varre a equipe de suporte hidratando as escalas a partir do `event_store` (Fonte da Verdade) e filtra candidatos que cumprem: Art. 386 (se mulher ou gênero nulo em modo protetivo), limite de 3 domingos (se homem), descanso de 11h pré e pós-turno (calculado via timestamps ISO) e máximo de 6 dias contínuos (OJ 410).
  4. O motor seleciona o atendente Pedro como melhor substituto e sugere a sexta-feira (dia futuro da mesma semana civil) com margem de +2 acima do quórum mínimo.
  5. O supervisor abre o painel, confere a fundamentação legal nos micro-cards em hover e homologa em 1 clique.
  6. Os agregados emitem `SolicitacaoEscalaHomologada`, `EscalaDiariaAtribuida` e `FolgaCompensatoriaAgendada` com OCC no `event_store`, atualizando as projeções `escalas_planejadas` e notificando ambos no Kairós.

### CUJ 2: Cobertura Emergencial de Ausência Imprevista no Sábado
* **Given**: A atendente Maria apresenta atestado médico às 06:30 da manhã de sábado, desfalecendo o Turno Manhã das 07:00 às 15:20.
* **When**: O supervisor acessa o Kairós e aciona o botão `"Cobertura Emergencial de Quórum"` para o Turno Manhã.
* **Then**: 
  1. O motor avalia instantaneamente quem na equipe teve `fim_previsto` anterior às 20:00 da sexta-feira (garantindo 11h de descanso até as 07:00 conforme Art. 66).
  2. O motor descarta quem já trabalhou 6 dias consecutivos para evitar a dobra da OJ 410.
  3. O painel exibe a lista ranqueada de atendentes elegíveis com telefone de contato e status de horas.
  4. O supervisor seleciona o colaborador contatado, homologa o chamado de emergência emitindo o evento `PlantaoEmergencialAlocado`, e a projeção `escalas_planejadas` reflete `origem_escala = 'EMERGENCIA'`.

### CUJ 3: Comparecimento Não Planejado em Dia de Folga Compensatória (Portaria 671)
* **Given**: O colaborador Carlos tem uma `FOLGA_COMPENSATORIA` agendada para a terça-feira.
* **When**: Carlos comparece à base do provedor às 08:00 e registra seu ponto no registrador REP-P web.
* **Then**: 
  1. O REP-P aceita a marcação imediatamente com HTTP 200, gravando o evento `PontoRegistrado` na stream, NSR sequencial e hash SHA-256 inalterados.
  2. O motor do PTRP identifica o choque com a escala projetada e emite o evento de domínio `FolgaCompensatoriaInvalidadaPorComparecimento`.
  3. A projeção do espelho mensal exibe o aviso passivo `alerta_auditoria = 'BATIDA_EM_FOLGA_COMPENSATORIA'`, permitindo ao supervisor reagendar a folga ou liquidar como hora extra 100%.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Visão Arquitetural & Event Sourcing / CQRS (ADR-002 / ADR-003 / ADR-006)

O módulo de escalas segue a Clean Architecture concêntrica e obedece estritamente à regra de **Primazia do Evento sobre o Estado**:

```
[ Frontend: React 19 + TanStack Query (Manrope / Fira Code / Deep Oceanic Cyan) ]
                                  │ (HTTP REST / JSON)
                                  ▼
[ Routers: backend/routers/escalas.py ] (FastAPI + RBAC)
                                  │ (Command / Query Dispatch)
                                  ▼
[ Core Domains: backend/domains/escalas.py ]
   ├── EscalaColaboradorAggregate / SolicitacaoEscalaAggregate (AggregateRoot)
   └── EscalasCalculationEngine (Motor Determinístico Puro: Art. 66, 67, 386, OJ 410)
                                  │
           ┌──────────────────────┴──────────────────────┐
           ▼ (Escrita Imutável - Fonte da Verdade)       ▼ (Leitura Rápida - Read Models)
[ EventStorePort ]                              [ EscalasProjectionPort ]
           │                                             │
           ▼                                             ▼
[ SqlEventStoreRepository ]                     [ SqlEscalasProjectionRepository ]
  (event_store + aggregate_snapshots)             (escalas_planejadas, solicitacoes_escala)
```

```mermaid
sequenceDiagram
    autonumber
    actor Colab as Colaborador (App/Web)
    actor Sup as Supervisor (Painel Kairós)
    participant API as Router (FastAPI)
    participant Agg as Solicitacao/Escala Aggregate
    participant ES as SqlEventStoreRepository (event_store)
    participant Proj as EscalasProjector (CQRS Read Model)

    Colab->>API: POST /api/escalas/solicitacoes (Pedido de folga no domingo)
    API->>Agg: submeter_solicitacao(...)
    Agg->>Agg: raise_event("SolicitacaoEscalaSubmetida", ...)
    API->>ES: append_to_stream("solicitacao-{id}", events, expected_version=0)
    ES-->>API: Persistido no event_store
    API->>Proj: projetar_solicitacao(events)
    API-->>Colab: 201 Created

    Sup->>API: GET /api/escalas/substitutos-elegiveis?data=D&turno_id=T
    API->>ES: Hidratar streams "escala-{colab_id}" (Fonte da Verdade)
    API->>Engine: validar_candidato_substituto & sugerir_dia_folga_compensatoria
    Note over Engine: Valida Art. 386, Lei 10.101, Art. 66 (timestamps ISO),<br/>OJ 410 (<= 6 dias) e trava temporal (dia_atual > hoje)
    API-->>Sup: 200 OK (Candidatos ranqueados + dia futuro sugerido)

    Sup->>API: POST /api/escalas/solicitacoes/{id}/homologar
    API->>ES: read_stream("solicitacao-{id}") + read_stream("escala-{substituto_id}")
    Note over Agg: Valida estado na Fonte da Verdade (Anti-Eventual Consistency)
    Agg->>Agg: raise_event("SolicitacaoEscalaHomologada") & raise_event("EscalaDiariaAtribuida")
    API->>ES: append_to_stream(..., expected_version=V) (OCC Check)
    Note over ES: Se concorrência ocorrer, lança OptimisticConcurrencyError (HTTP 409)
    API->>Proj: atualizar_projecoes(events)
    API-->>Sup: 200 OK (Escala atualizada atomicamente)
```

---

### 2. Modelo de Dados Relacional Dual-Dialect (PostgreSQL & SQLite)

* **Fonte da Verdade Transacional:** Utiliza as tabelas canônicas já existentes `event_store` e `aggregate_snapshots` (`backend/database.py`), gravando streams `solicitacao-{id}` e `escala-{colaborador_id}` sem operações de `UPDATE` ou `DELETE`.
* **Cadastro Administrativo (CRUD Direto) & Projeções de Leitura (CQRS):**

```sql
-- 1. Migração Idempotente na tabela colaboradores (Proteção Afirmativa com DEFAULT NULL)
-- Se genero IS NULL e regra_escala_dominical == 'AUTO', motor aplica regime quinzenal protetivo (Art. 386)
ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS genero VARCHAR(1) DEFAULT NULL;
ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS regra_escala_dominical TEXT DEFAULT 'AUTO';

-- 2. Cadastro Administrativo de Turnos de Trabalho Operacionais (CRUD Estático - ADR-006 NG1)
CREATE TABLE IF NOT EXISTS turnos_trabalho (
    id SERIAL PRIMARY KEY, -- INTEGER PRIMARY KEY AUTOINCREMENT no SQLite
    empresa_id INTEGER NOT NULL,
    nome TEXT NOT NULL, -- 'Manhã', 'Tarde', 'Noite', 'Madrugada'
    horario_inicio TEXT NOT NULL, -- Formato 'HH:MM' (ex: '23:00')
    horario_fim TEXT NOT NULL,    -- Formato 'HH:MM' (ex: '07:00')
    duracao_minutos INTEGER NOT NULL DEFAULT 480,
    intervalo_minutos INTEGER NOT NULL DEFAULT 60,
    quorum_minimo INTEGER NOT NULL DEFAULT 4,
    cor_identificadora TEXT DEFAULT '#0284C7',
    ativo INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_turnos_empresa_ativo ON turnos_trabalho(empresa_id, ativo);

-- 3. Projeção de Leitura CQRS: Escalas Planejadas Diárias (Read Model derivado do Event Store)
-- Timestamps ISO-8601 (inicio_previsto / fim_previsto) garantem precisão em turnos que cruzam a meia-noite
CREATE TABLE IF NOT EXISTS escalas_planejadas (
    id SERIAL PRIMARY KEY,
    colaborador_id INTEGER NOT NULL,
    turno_id INTEGER NOT NULL,
    data TEXT NOT NULL, -- Data de início da jornada 'YYYY-MM-DD'
    inicio_previsto TEXT NOT NULL, -- ISO-8601 completo: '2026-11-14T23:00:00'
    fim_previsto TEXT NOT NULL,    -- ISO-8601 completo: '2026-11-15T07:00:00'
    tipo_dia TEXT NOT NULL CHECK(tipo_dia IN (
        'TRABALHO', 
        'DSR_DOMINGO', 
        'FOLGA_COMPENSATORIA', 
        'FOLGA_SABADO_COMPENSADA', 
        'FERIADO', 
        'FOLGA_CONCEDIDA'
    )),
    origem_escala TEXT NOT NULL DEFAULT 'GRADE_REGULAR', -- 'GRADE_REGULAR', 'SUBSTITUICAO', 'EMERGENCIA'
    solicitacao_origem_id INTEGER NULL,
    stream_version INTEGER NOT NULL DEFAULT 1,
    publicada INTEGER NOT NULL DEFAULT 1,
    atualizado_em TEXT NOT NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
    FOREIGN KEY(turno_id) REFERENCES turnos_trabalho(id) ON DELETE RESTRICT,
    FOREIGN KEY(solicitacao_origem_id) REFERENCES solicitacoes_escala(id) ON DELETE SET NULL,
    CONSTRAINT uq_escala_colab_data UNIQUE (colaborador_id, data)
);
CREATE INDEX IF NOT EXISTS idx_escalas_data_turno ON escalas_planejadas(data, turno_id);
CREATE INDEX IF NOT EXISTS idx_escalas_colab_data ON escalas_planejadas(colaborador_id, data);
CREATE INDEX IF NOT EXISTS idx_escalas_solicitacao_origem ON escalas_planejadas(solicitacao_origem_id);

-- 4. Projeção de Leitura CQRS: Solicitações de Escala (Read Model derivado do Event Store)
CREATE TABLE IF NOT EXISTS solicitacoes_escala (
    id SERIAL PRIMARY KEY,
    colaborador_id INTEGER NOT NULL,
    tipo_solicitacao TEXT NOT NULL CHECK(tipo_solicitacao IN (
        'FOLGA_DOMINGO', 
        'TROCA_TURNO', 
        'COBERTURA_EMERGENCIAL',
        'FOLGA_COMPENSATORIA'
    )),
    data_solicitada TEXT NOT NULL, -- 'YYYY-MM-DD'
    turno_solicitado_id INTEGER NOT NULL,
    motivo TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDENTE' CHECK(status IN ('PENDENTE', 'APROVADO', 'RECUSADO', 'CANCELADO')),
    substituto_id INTEGER NULL,
    data_folga_compensatoria TEXT NULL, -- 'YYYY-MM-DD' futura na mesma semana
    stream_version INTEGER NOT NULL DEFAULT 1,
    aprovado_por_usuario_id INTEGER NULL,
    aprovado_em TEXT NULL,
    justificativa_decisao TEXT NULL,
    criado_em TEXT NOT NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
    FOREIGN KEY(substituto_id) REFERENCES colaboradores(id) ON DELETE SET NULL,
    FOREIGN KEY(turno_solicitado_id) REFERENCES turnos_trabalho(id) ON DELETE RESTRICT,
    FOREIGN KEY(aprovado_por_usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_solicitacoes_status ON solicitacoes_escala(status, data_solicitada);
```

---

### 3. Agregados Event-Sourced & Motor de Domínio Puro (`backend/domains/escalas.py`)

O módulo de domínio implementa os Agregados herdando de `AggregateRoot` (`backend/core/events.py`) e o motor de cálculo puro `EscalasCalculationEngine`:

```python
from datetime import datetime, timedelta, date
from typing import Optional
from ..core.events import AggregateRoot, DomainEvent


class EscalaColaboradorAggregate(AggregateRoot):
    """Agregado Event-Sourced da agenda de escalas de um colaborador (stream: escala-{id})."""
    def __init__(self, colaborador_id: int):
        super().__init__(aggregate_type="escala", aggregate_id=str(colaborador_id))
        self.colaborador_id = colaborador_id
        self.dias: dict[str, dict] = {} # data -> {tipo_dia, turno_id, inicio_previsto, fim_previsto}

    def on_escaladiariaatribuida(self, event: DomainEvent) -> None:
        p = event.payload
        self.dias[p["data"]] = {
            "turno_id": p["turno_id"],
            "tipo_dia": p["tipo_dia"],
            "inicio_previsto": p["inicio_previsto"],
            "fim_previsto": p["fim_previsto"],
            "origem_escala": p.get("origem_escala", "GRADE_REGULAR"),
        }

    def on_folgacompensatoriaagendada(self, event: DomainEvent) -> None:
        p = event.payload
        self.dias[p["data"]] = {
            "turno_id": p["turno_id"],
            "tipo_dia": "FOLGA_COMPENSATORIA",
            "inicio_previsto": p["inicio_previsto"],
            "fim_previsto": p["fim_previsto"],
            "origem_escala": "SUBSTITUICAO",
        }

    def on_folgacompensatoriainvalidadaporcomparecimento(self, event: DomainEvent) -> None:
        p = event.payload
        if p["data"] in self.dias:
            self.dias[p["data"]]["alerta_auditoria"] = "BATIDA_EM_FOLGA_COMPENSATORIA"


class EscalasCalculationEngine:
    """
    Motor determinístico de validação legal e alocação de escalas (CLT / TST / Portaria 671).
    """

    @staticmethod
    def calcular_timestamps_turno(data_str: str, horario_inicio: str, horario_fim: str) -> tuple[datetime, datetime]:
        """Normaliza início e fim em datetime considerando turnos noturnos que cruzam a meia-noite."""
        dt_base = datetime.strptime(data_str, "%Y-%m-%d").date()
        t_ini = datetime.strptime(horario_inicio, "%H:%M").time()
        t_fim = datetime.strptime(horario_fim, "%H:%M").time()
        dt_inicio = datetime.combine(dt_base, t_ini)
        dt_fim_base = dt_base + timedelta(days=1) if t_fim <= t_ini else dt_base
        dt_fim = datetime.combine(dt_fim_base, t_fim)
        return dt_inicio, dt_fim

    @staticmethod
    def _contar_dias_consecutivos(dt_alvo: date, historico_escalas: list[dict]) -> int:
        """Conta quantos dias consecutivos anteriores (e subsequentes) contêm 'TRABALHO'."""
        dias_trabalho = {e["data"] for e in historico_escalas if e["tipo_dia"] == "TRABALHO"}
        cont_antes = 0
        cursor = dt_alvo - timedelta(days=1)
        while str(cursor) in dias_trabalho:
            cont_antes += 1
            cursor -= timedelta(days=1)

        cont_depois = 0
        cursor = dt_alvo + timedelta(days=1)
        while str(cursor) in dias_trabalho:
            cont_depois += 1
            cursor += timedelta(days=1)

        return cont_antes + cont_depois

    @staticmethod
    def _validar_interjornada_11h(
        dt_alvo: date,
        turno_alvo: dict,
        historico_escalas: list[dict]
    ) -> Optional[str]:
        """Valida o intervalo mínimo de 11h entre turnos pré e pós data_alvo (Art. 66 CLT)."""
        alvo_ini, alvo_fim = EscalasCalculationEngine.calcular_timestamps_turno(
            str(dt_alvo), turno_alvo["horario_inicio"], turno_alvo["horario_fim"]
        )
        for e in historico_escalas:
            if e["tipo_dia"] != "TRABALHO":
                continue
            e_ini = datetime.fromisoformat(e["inicio_previsto"])
            e_fim = datetime.fromisoformat(e["fim_previsto"])

            if e_fim <= alvo_ini:
                descanso_h = (alvo_ini - e_fim).total_seconds() / 3600.0
                if descanso_h < 11.0:
                    return f"CLT_ART_66: Descanso pré-turno de {descanso_h:.1f}h viola o mínimo de 11h."
            elif e_ini >= alvo_fim:
                descanso_h = (e_ini - alvo_fim).total_seconds() / 3600.0
                if descanso_h < 11.0:
                    return f"CLT_ART_66: Descanso pós-turno de {descanso_h:.1f}h viola o mínimo de 11h."
        return None

    @staticmethod
    def validar_candidato_substituto(
        candidato: dict,
        data_alvo: str,
        turno_alvo: dict,
        historico_escalas: list[dict]
    ) -> tuple[bool, list[str]]:
        """
        Valida se um colaborador pode assumir um plantão sem violar a legislação.
        Aplica regime protetivo (Art. 386) caso gênero seja NULL e regra seja AUTO.
        """
        bloqueios = []
        dt_alvo = datetime.strptime(data_alvo, "%Y-%m-%d").date()
        eh_domingo = dt_alvo.weekday() == 6

        genero = (candidato.get("genero") or "").upper()
        regra = candidato.get("regra_escala_dominical", "AUTO")

        # 1. Validação Art. 386 CLT (Mulheres ou Gênero Nulo em modo protetivo)
        deve_aplicar_386 = (regra == "QUINZENAL_ESTRITA") or (regra == "AUTO" and genero in ("F", ""))
        if eh_domingo and deve_aplicar_386:
            domingo_anterior = dt_alvo - timedelta(days=7)
            if any(e["data"] == str(domingo_anterior) and e["tipo_dia"] == "TRABALHO" for e in historico_escalas):
                bloqueios.append("CLT_ART_386: Escala quinzenal obrigatória (Art. 386 CLT / proteção afirmativa). Trabalhou no domingo anterior.")

        # 2. Validação Homens (Lei 10.101/2000 - Máximo 3 domingos trabalhados no mês)
        deve_aplicar_lei_10101 = (regra == "MENSAL_LEI_10101") or (regra == "AUTO" and genero == "M")
        if eh_domingo and deve_aplicar_lei_10101:
            domingos_trabalhados = sum(
                1 for e in historico_escalas
                if e["tipo_dia"] == "TRABALHO" and datetime.strptime(e["data"], "%Y-%m-%d").date().weekday() == 6
                and datetime.strptime(e["data"], "%Y-%m-%d").date().month == dt_alvo.month
                and datetime.strptime(e["data"], "%Y-%m-%d").date().year == dt_alvo.year
            )
            if domingos_trabalhados >= 3:
                bloqueios.append("LEI_10101: Limite legal mensal de 3 domingos trabalhados atingido para colaborador masculino.")

        # 3. Validação OJ 410 SDI-1 TST (Máximo de 6 dias consecutivos de trabalho)
        dias_consecutivos = EscalasCalculationEngine._contar_dias_consecutivos(dt_alvo, historico_escalas)
        if dias_consecutivos >= 6:
            bloqueios.append(f"OJ_410_TST: Convocação geraria {dias_consecutivos + 1} dias contínuos sem repouso semanal (limite de 6 dias).")

        # 4. Validação Art. 66 CLT (Descanso Interjornada de 11h com timestamps ISO)
        bloqueio_11h = EscalasCalculationEngine._validar_interjornada_11h(dt_alvo, turno_alvo, historico_escalas)
        if bloqueio_11h:
            bloqueios.append(bloqueio_11h)

        return (len(bloqueios) == 0, bloqueios)

    @staticmethod
    def sugerir_dia_folga_compensatoria(
        substituto_id: int,
        data_domingo: str,
        escalas_semana: list[dict],
        turnos_meta: dict[int, int],
        data_referencia_hoje: Optional[date] = None
    ) -> tuple[Optional[str], int]:
        """
        Identifica o melhor dia útil FUTURO da mesma semana civil para a folga compensatória.
        Bloqueia datas passadas (dia_atual <= hoje). Se não houver dia útil futuro na semana,
        retorna (None, 0) sinalizando necessidade de alocação na segunda-feira imediata ou dobra.
        """
        hoje = data_referencia_hoje or datetime.now().date()
        dt_dom = datetime.strptime(data_domingo, "%Y-%m-%d").date()
        inicio_semana = dt_dom - timedelta(days=6) # Segunda a Sábado
        candidatos_dia = []

        for offset in range(6):
            dia_atual = inicio_semana + timedelta(days=offset)
            if dia_atual <= hoje:
                continue # Trava temporal: nunca alocar folga compensatória no passado

            dia_str = str(dia_atual)
            escala_substituto = next((e for e in escalas_semana if e["colaborador_id"] == substituto_id and e["data"] == dia_str), None)
            if not escala_substituto or escala_substituto["tipo_dia"] != "TRABALHO":
                continue

            turno_id = escala_substituto["turno_id"]
            meta = turnos_meta.get(turno_id, 4)
            escalados_no_turno = sum(1 for e in escalas_semana if e["data"] == dia_str and e["turno_id"] == turno_id and e["tipo_dia"] == "TRABALHO")
            margem = escalados_no_turno - meta

            if margem >= 0:
                candidatos_dia.append((dia_str, margem))

        if not candidatos_dia:
            return (None, 0)

        candidatos_dia.sort(key=lambda x: x[1], reverse=True)
        return candidatos_dia[0]
```

---

### 4. Contratos de API REST (FastAPI & Pydantic v2)

1. **`GET /api/escalas/heatmap`**
   * *Query Params:* `empresa_id: int`, `mes_ano: str` (ex: `2026-11`), `departamento: str`
   * *Response 200:* Grade projetada com contadores agregados por turno.
2. **`GET /api/escalas/substitutos-elegiveis`**
   * *Query Params:* `data: str`, `turno_id: int`
   * *Response 200:* Lista ranqueada hidratada diretamente da stream do `event_store` (Fonte da Verdade).
3. **`POST /api/escalas/solicitacoes/{id}/homologar`**
   * *Payload:* `{ "substituto_id": 42, "data_folga_compensatoria": "2026-11-18", "expected_version": 1, "justificativa": "..." }`
   * *Response 200:* `{ "status": "APROVADO", "stream_events_appended": 3 }` (Retorna `HTTP 409 Conflict` se ocorrer `OptimisticConcurrencyError`).

---

### 5. Frontend UI & Design System Kairós (React 19 + Tailwind v4)

Alinhado estritamente à **Seção 2 do `AGENTS.md` (Deep Oceanic Cyan & Coesão Tipográfica)**:

* **Tipografia Exclusiva:**
  * **Display / Marca / Títulos / Interface / Navegação:** `Manrope` (Google Fonts: 400, 500, 600, 700, 800 — coesão absoluta estilo *Modern HR SaaS*).
  * **Contadores Tabulares de Quórum / Horários / Registros:** `Fira Code` (Google Fonts: 400, 500, 600 — precisão técnica e tabular-nums).
* **Paleta Dominante (Deep Oceanic Cyan):**
  * **Acento Primário:** Nordic Cyan (`#0284C7` / `#38BDF8` / `#0EA5E9`).
  * **Bases & Superfícies:** Deep Oceanic Midnight (`#0A101D`) / Canvas Claro (`#F8FAFC`) / Cards (`#FFFFFF` no claro, `#0D1524` e `#131E33` no escuro) / Bordas (`#1E2D44` e `#E2E8F0`).
  * **Semântica de Quórum:**
    * Quórum Saudável / Pleno: Soft Emerald (`#10B981`).
    * Quórum na Margem Exata / Alerta: Amber Muted (`#F59E0B`).
    * Déficit Crítico de Quórum: Rose (`#F43F5E`) com pulso sutil.
* **Diretório da Feature:** `frontend/src/features/escalas/`
  * `EscalaHeatmap.tsx`: Matriz interativa de dias do mês contra turnos operacionais.
  * `HomologacaoDrawer.tsx`: Painel retrátil lateral acionado ao clicar em um turno com solicitação pendente.
  * `LegalTooltip.tsx`: Micro-card em hover com ícone `?` exibindo o texto literal da legislação:
    * **CLT Art. 386:** *"Havendo trabalho aos domingos, será organizada uma escala de revezamento quinzenal, que favoreça o repouso dominical da mulher."*
    * **Lei 10.101/2000 Art. 6º:** *"O repouso semanal remunerado deverá coincidir, pelo menos uma vez no período máximo de quatro semanas, com o domingo..."*
    * **OJ 410 SDI-1 TST:** *"Viola o art. 7º, XV, da CF a concessão de repouso semanal remunerado após o 7º dia consecutivo de trabalho, importando no seu pagamento em dobro."*
    * **CLT Art. 66:** *"Entre 2 (duas) jornadas de trabalho haverá um período mínimo de 11 (onze) horas consecutivas para descanso."*

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Permuta Livre P2P (Troca Direta entre Atendentes sem Triagem Central)

* **Pros:** Maior autonomia inicial para os atendentes negociarem preferências de horário diretamente entre si.
* **Cons:** Alto risco de desfalque de quórum nos turnos de pico; possibilidade de conluio entre colaboradores gerando acúmulo desproporcional de banco de horas ou sobrecarga física; violação desatenta de descansos legais obrigatórios (Art. 66 e OJ 410) por desconhecimento da CLT.
* **Reason for Rejection:** *Rejected by author: Em centrais de atendimento e suporte técnico de ISP com quórum mínimo obrigatório, a troca não supervisionada compromete o SLA de atendimento aos clientes e gera passivos trabalhistas graves.*

### Alternative B: Persistência CRUD Direta (Mutação por `UPDATE`/`DELETE`) em vez de Event Sourcing

* **Pros:** Menor número de classes de domínio na escrita inicial.
* **Cons:** Destrói o histórico factual de trocas e aprovações, viola a Cláusula V da Constituição do Kairós (ADR-006 e AGENTS.md Regra 5) e impede *Time Travel* para perícias trabalhistas.
* **Reason for Rejection:** *Rejected by Constitutional Mandate (ADR-006): Todo o Core Transacional (`core/escalas`) opera estritamente com Event Sourcing imutável no `event_store` e projeções de leitura CQRS.*

### Alternative C: Priorização do Dashboard de Custo Financeiro na Fase 1

* **Pros:** Visibilidade gerencial imediata em reais (R$) sobre o impacto orçamentário de horas extras.
* **Cons:** Exigiria persistência de dados salariais nominais no schema da tabela `colaboradores`, criando atritos de privacidade (LGPD) e quebra de sigilo salarial entre supervisores operacionais.
* **Reason for Rejection:** *Rejected by author: Postergado para momento oportuno com modelo de governança e RBAC salarial segregado.*

### Alternative D: Concessão de Folga Compensatória em Semanas Diferentes do Domingo Trabalhado

* **Pros:** Maior flexibilidade no calendário mensal para escolher dias fora da semana do plantão.
* **Cons:** Violação frontal da Lei nº 605/49 e Súmula 146 do TST, exigindo pagamento em dobro (100%).
* **Reason for Rejection:** *Rejected by author: Risco jurídico inaceitável de passivo trabalhista automático.*

--------------------------------------------------------------------------------

## Non-Functional Requirements

### Security & Privacy (LGPD & RBAC)
* **Controle de Acesso Baseado em Funções (RBAC):** Criação de escalas, homologação e consulta de substitutos restritas às roles `gestor` e `admin`.
* **Minimização e Proteção Afirmativa:** Atributo `genero` inicia como `NULL` e é usado estritamente para proteção do Art. 386 CLT, sem exposição pública.

### Performance & Latency
* **Hidratação Acelerada & Read Models:** Consultas do heatmap leem diretamente da projeção indexada `escalas_planejadas` (< 50ms). Comandos de validação e homologação hidratam as streams recentes (com suporte a snapshots de `aggregate_snapshots`), garantindo validação na Fonte da Verdade em < 100ms.
* **Concorrência Otimista (OCC):** O `SqlEventStoreRepository` valida `expected_version` via `UNIQUE(stream_id, version)`, lançando `OptimisticConcurrencyError` (HTTP 409) em colisões simultâneas entre dois supervisores.

### Rollout, Backward Compatibility & Rollback
* **Compatibilidade Retroativa com o Kairós Legado:** A coleta de ponto REP-P continua aceitando marcações com HTTP 200. Caso uma batida coincida com uma `FOLGA_COMPENSATORIA` projetada, o PTRP emite o evento `FolgaCompensatoriaInvalidadaPorComparecimento` sem impedir o registro do ponto.
* **Migração Idempotente:** Inclusão segura de `genero` (`DEFAULT NULL`) e `regra_escala_dominical` (`DEFAULT 'AUTO'`) em `colaboradores`.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `backend/database.py` (Modify)
* **Type / Scope:** Infraestrutura de Persistência / Schema Relacional
* **Proposed Changes:** 
  * Adicionar migração idempotente na tabela `colaboradores` para colunas `genero VARCHAR(1) DEFAULT NULL` e `regra_escala_dominical TEXT DEFAULT 'AUTO'`.
  * Adicionar DDL para o cadastro estático `turnos_trabalho` e para as projeções CQRS `escalas_planejadas` (incluindo `inicio_previsto`, `fim_previsto`, `stream_version` e `FOREIGN KEY(solicitacao_origem_id)`) e `solicitacoes_escala` (compatível com PostgreSQL e SQLite).
  * Criar índices compostos: `idx_escalas_data_turno`, `idx_escalas_colab_data`, `idx_escalas_solicitacao_origem` e `idx_solicitacoes_status`.

#### 2. `backend/domains/escalas.py` (Create)
* **Type / Scope:** Agregados Event-Sourced & Motor de Domínio Puro (Clean Architecture)
* **Proposed Changes:**
  * Implementar `EscalaColaboradorAggregate` e `SolicitacaoEscalaAggregate` herdando de `AggregateRoot` (`backend/core/events.py`).
  * Implementar eventos de domínio: `SolicitacaoEscalaSubmetida`, `SolicitacaoEscalaHomologada`, `EscalaDiariaAtribuida`, `FolgaCompensatoriaAgendada`, `PlantaoEmergencialAlocado`, `FolgaCompensatoriaInvalidadaPorComparecimento`.
  * Implementar `EscalasCalculationEngine` com métodos estáticos: `calcular_timestamps_turno`, `_contar_dias_consecutivos`, `_validar_interjornada_11h`, `validar_candidato_substituto` e `sugerir_dia_folga_compensatoria` (com trava temporal `dia_atual <= hoje`).

#### 3. `backend/core/ports.py` (Modify)
* **Type / Scope:** Arquitetura Concêntrica / Contratos de Interface (DIP)
* **Proposed Changes:**
  * Declarar `EscalasProjectionPort` para gerenciamento das projeções CQRS (`atualizar_projecoes_de_eventos`, `obter_turnos`, `obter_grade_mes`, `obter_solicitacoes_pendentes`).

#### 4. `backend/repositories/sql_repositories.py` (Modify)
* **Type / Scope:** Repositório de Projeções CQRS & Cadastros de Turno
* **Proposed Changes:**
  * Implementar `SqlEscalasProjectionRepository` para atualizar e consultar as projeções de leitura `escalas_planejadas` e `solicitacoes_escala`, além de gerenciar o cadastro de `turnos_trabalho`.
  * Toda escrita nas streams do agregado ocorre via `SqlEventStoreRepository` (`backend/repositories/sql_event_store.py`) com OCC.

#### 5. `backend/routers/escalas.py` (Create)
* **Type / Scope:** Roteador HTTP / Command & Query Handlers (FastAPI)
* **Proposed Changes:**
  * Endpoints de Query (Read Models): `GET /api/escalas/turnos`, `GET /api/escalas/heatmap`.
  * Endpoint de Validação na Fonte da Verdade: `GET /api/escalas/substitutos-elegiveis`.
  * Endpoints de Command (Event Store + OCC -> Projeção): `POST /api/escalas/solicitacoes`, `POST /api/escalas/solicitacoes/{id}/homologar`, `POST /api/escalas/emergencia/alocar` (com tratamento HTTP 409 para `OptimisticConcurrencyError`).

#### 6. `backend/domains/ptrp.py` (Modify)
* **Type / Scope:** Integração com Portaria 671 / Tratamento de Ponto
* **Proposed Changes:**
  * Ao processar marcação válida (HTTP 200) em dia de `FOLGA_COMPENSATORIA`, emitir `FolgaCompensatoriaInvalidadaPorComparecimento` e sinalizar pendência passiva no espelho mensal.

#### 7. `backend/main.py` (Modify)
* **Type / Scope:** Aplicação Principal FastAPI
* **Proposed Changes:**
  * Registrar `escalas.router` com prefixo `/api/escalas`.

#### 8. `frontend/src/features/escalas/types.ts` (Create)
* **Type / Scope:** Tipagem TypeScript
* **Proposed Changes:**
  * Tipos estritos: `Turno`, `EscalaDia`, `HeatmapResponse`, `SolicitacaoEscala`, `CandidatoSubstituto`, `StatusQuorum`.

#### 9. `frontend/src/features/escalas/api.ts` (Create)
* **Type / Scope:** Camada de Dados (TanStack Query v5)
* **Proposed Changes:**
  * Hooks reativos: `useEscalaHeatmap`, `useSubstitutosElegiveis`, `useCriarSolicitacao`, `useHomologarSolicitacao`.

#### 10. `frontend/src/features/escalas/EscalaHeatmap.tsx` (Create)
* **Type / Scope:** Interface Visual (React 19 + Tailwind v4)
* **Proposed Changes:**
  * Matriz de cobertura com paleta Deep Oceanic Cyan (`#0284C7`, `#10B981`, `#F59E0B`, `#F43F5E`), títulos em `Manrope` e contadores em `Fira Code`.

#### 11. `frontend/src/features/escalas/HomologacaoDrawer.tsx` (Create)
* **Type / Scope:** Drawer de Decisão do Supervisor
* **Proposed Changes:**
  * Painel lateral retrátil com ranking de substitutos elegíveis, sugestão de folga futura na semana e botão de homologação em 1 clique.

#### 12. `frontend/src/features/escalas/LegalTooltip.tsx` (Create)
* **Type / Scope:** Componente de Transparência Jurídica
* **Proposed Changes:**
  * Micro-card em hover com ícone `?` exibindo os textos literais da CLT / TST.

#### 13. `frontend/src/features/escalas/EmergenciaModal.tsx` (Create)
* **Type / Scope:** Modal de Cobertura Emergencial
* **Proposed Changes:**
  * Modal rápido de acionamento para faltas de última hora com validação de 11h.

#### 14. `tests/unit/test_escalas_engine.py` (Create)
* **Type / Scope:** Testes Unitários (pytest)
* **Proposed Changes:**
  * Testes cobrindo Art. 386 (inclusive gênero `NULL` protetivo), Lei 10.101/2000, OJ 410 ($\le 6$ dias), Art. 66 (turnos noturnos cruzando meia-noite), trava temporal (nunca sugerir folga no passado) e *Replay* de eventos no `EscalaColaboradorAggregate`.

#### 15. `tests/integration/test_escalas_api.py` (Create)
* **Type / Scope:** Testes de Integração, OCC e Portaria 671 (pytest + httpx)
* **Proposed Changes:**
  * Testes RBAC, fluxo completo Event Store -> Projeção, conflito OCC (HTTP 409) em homologações concorrentes e registro HTTP 200 no REP-P em dia de folga compensatória.

#### 16. `docs/designs/SITEMAP.md` (Modify)
* **Type / Scope:** Governança Documental
* **Proposed Changes:**
  * Manter registro atualizado no mapa de designs.

---

### Verification Plan

* **Verificação de Compilação & Frontend Build:**
  ```bash
  cd frontend
  npm run build
  ```
* **Execução dos Testes Automatizados (Backend):**
  ```bash
  pytest tests/unit/test_escalas_engine.py tests/integration/test_escalas_api.py -v
  ```
* **Cobertura Mínima de Domínio:**
  ```bash
  pytest --cov=backend/domains/escalas tests/unit/test_escalas_engine.py
  ```
* **Higiene do Banco e Idempotência:**
  ```bash
  python reset_ambiente.py
  ```

--------------------------------------------------------------------------------

*Drafted & Remediated with EGM*
