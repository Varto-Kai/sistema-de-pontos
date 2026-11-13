# Organizador Inteligente de Escalas & Motor de Decisão Operacional (Call Center / Provedor)

* **Author:** Victor Lacerda (@Varto-Kai)
* **Status:** Approved (Stage 9 Implementation Readiness Complete)
* **Date:** 2026-11-13

--------------------------------------------------------------------------------

## Overview

O **Organizador Inteligente de Escalas & Motor de Decisão Operacional** automatiza o planejamento e a gestão de escalas de suporte técnico e call center para provedores de internet (ISPs). O sistema substitui o controle manual e fragmentado em planilhas por um motor de decisão determinístico integrado nativamente ao ecossistema Kairós (REP-P e PTRP). 

A solução audita continuamente a capacidade operacional da equipe frente a metas fixas de quórum por turno, aplica de forma estrita as regras da CLT e jurisprudência do TST (Art. 386 para mulheres, Lei 10.101/2000 para homens, intervalo interjornada de 11h do Art. 66 e a trava de descanso em até 6 dias da OJ 410 da SDI-1 do TST), apoia o supervisor na triagem e homologação de solicitações de folga e aloca automaticamente a folga compensatória na mesma semana civil através de um calendário visual de capacidade.

## The Problem

A gestão de escalas de suporte técnico e atendimento 24/7 em provedores de internet representa um dos maiores detratores de produtividade dos supervisores operacionais e uma fonte crítica de passivos trabalhistas:

1. **Sobrecarga Cognitiva e Decisória do Supervisor:** Supervisores de call center gastam horas semanais calculando manualmente escalas em planilhas externas para balancear jornadas de 44 horas semanais, folgas compensatórias de domingos e feriados, e o expediente estendido de sábados com 8 horas.
2. **Complexidade Regulatória e Risco Jurídico (CLT & TST):** O supervisor precisa cruzar mentalmente regras assimétricas da legislação trabalhista:
   * **Revezamento Dominical de Mulheres (Art. 386 da CLT / Tema 1024 STF):** Escala quinzenal estrita (1 domingo trabalhado seguido obrigatoriamente por 1 domingo de folga).
   * **Revezamento Dominical de Homens (Lei 10.101/2000 / Lei 605/49):** Máximo de 3 domingos trabalhados no mês, com pelo menos 1 folga dominical obrigatória.
   * **Descanso Semanal Contínuo (OJ 410 da SDI-1 do TST):** Proibição de trabalho por mais de 6 dias consecutivos sem folga semanal remunerada (a concessão de folga no 7º dia ou posterior obriga o pagamento de todo o período em dobro).
   * **Descanso Interjornada de 11 Horas (Art. 66 da CLT):** Intervalo mínimo inegociável entre o encerramento de uma jornada e o início da seguinte.
3. **Ausência de Modelo de Escala Dinâmica no Kairós:** O schema atual da tabela `colaboradores` armazena horários fixos (`escala_tipo = '5x2'`, `horario_entrada = '08:00'`). Não existe persistência de agenda diária de turnos planejados, impossibilitando a gestão de folgas móveis, rodízio e remanejamento atômico no PTRP.
4. **Vulnerabilidade a Desfalques de Quórum:** Ausências imprevistas (faltas e atestados de última hora) geram pânico operacional, levando a convocações emergenciais que violam o intervalo de 11h ou sobrecarregam os mesmos operadores repetidamente.

## Goals

* **G1 (Persistência e Modelagem de Escalas Diárias):** Criar as estruturas de dados relacionais (`turnos_trabalho`, `escalas_planejadas`, `solicitacoes_escala`) e a migração idempotente de atributos legais (`genero`, `regra_escala_dominical`) em `colaboradores`.
* **G2 (Motor Determinístico de Elegibilidade CLT & TST):** Implementar um motor de domínio puro em Python que valida automaticamente e rejeita substituições que infrinjam os Arts. 66, 67, 386 da CLT, a Lei 10.101/2000 e a OJ 410 do TST.
* **G3 (Alocação Inteligente de Folga Compensatória na Mesma Semana):** Sugerir automaticamente para o substituto o dia útil da mesma semana civil com maior margem de quórum excedente, prevenindo passivo de dobra salarial (Súmula 146 TST).
* **G4 (Calendário Visual de Capacidade e Ergonomia Operacional):** Fornecer interface em React 19 com heatmap semafórico de cobertura por turno e drawer lateral de triagem com homologação em 1 clique para o supervisor.
* **G5 (Tooltips de Fundamentação Jurídica em Hover):** Exibir micro-cards contextuais com o texto da lei ao passar o mouse sobre cada badge ou restrição, garantindo transparência ao supervisor e aos operadores.
* **G6 (Modo de Cobertura Emergencial de Quórum):** Permitir a busca instantânea de substitutos aptos para ausências de última hora, filtrando estritamente quem cumpre o descanso de 11h.
* **G7 (Inviolabilidade da Portaria MTP nº 671/2021):** Assegurar que batidas de ponto em dias de folga compensatória planejada sejam registradas com sucesso (HTTP 200, NSR sequencial e hash SHA-256), emitindo apenas evento passivo de reconciliação no PTRP.

## Non-Goals

* **NG1 (Geração de Escalas por Algoritmos Genéticos ou IA Generativa):** A escala base segue templates determinísticos e horários contratuais configurados pela gestão.
* **NG2 (Negociação P2P Desregulada sem Aprovação do Supervisor):** Nenhuma alteração de escala entra em vigor sem a homologação formal do supervisor responsável.
* **NG3 (Cálculo Financeiro de Salários e Folha Líquida):** O cálculo financeiro de custos e valores nominais permanece fora de escopo nesta fase devido a requisitos de sigilo salarial e RBAC.
* **NG4 (Compensação em Semana Diferente do Domingo Trabalhado):** O sistema não permitirá agendamento de folga compensatória de domingo fora da semana civil correspondente, eliminando o risco da Súmula 146 do TST.

## Open Questions

*Nenhuma pergunta em aberto no momento. Todos os parâmetros de jornada (44h, sábados de 8h, revezamento de domingos, quórum por turno e prazos de antecedência de 48h-72h) foram resolvidos e alinhados na etapa de concepção.*

## Critical User Journeys (CUJs)

### CUJ 1: Solicitação Planejada de Folga Dominical com Alocação Automática de Folga Compensatória
* **Given**: O atendente João está escalado para trabalhar no próximo domingo (Turno Manhã, quórum mínimo: 4 atendentes).
* **When**: João submete uma solicitação de folga para o domingo com 72h de antecedência pelo app Kairós.
* **Then**: 
  1. O sistema detecta que o Turno Manhã ficaria com 3 atendentes (déficit de 1 posto).
  2. O motor varre a equipe de suporte e filtra os candidatos que cumprem: Art. 386 (se mulher), limite de 3 domingos (se homem), descanso de 11h pré e pós-turno e máximo de 6 dias contínuos (OJ 410).
  3. O motor seleciona o atendente Pedro como melhor substituto e identifica que a quarta-feira tem 6 atendentes escalados (margem de +2 acima do quórum mínimo).
  4. O supervisor abre o painel, visualiza a recomendação com o botão `"Aprovar: Pedro assume Domingo e folga na Quarta-feira"`, confere a fundamentação legal nos micro-cards em hover e homologa em 1 clique.
  5. As tabelas `escalas_planejadas` de João e Pedro são atualizadas atomicamente e ambos recebem notificação no Kairós.

### CUJ 2: Cobertura Emergencial de Ausência Imprevista no Sábado
* **Given**: A atendente Maria apresenta atestado médico às 06:30 da manhã de sábado, desfalecendo o Turno Manhã das 07:00 às 15:20.
* **When**: O supervisor acessa o Kairós e aciona o botão `"Cobertura Emergencial de Quórum"` para o Turno Manhã.
* **Then**: 
  1. O motor avalia instantaneamente quem na equipe encerrou expediente na sexta-feira antes das 20:00 (garantindo 11h de descanso até as 07:00 conforme Art. 66).
  2. O motor descarta quem já trabalhou 6 dias consecutivos para evitar a dobra da OJ 410.
  3. O painel exibe a lista ranqueada de atendentes elegíveis com telefone de contato e status de horas.
  4. O supervisor seleciona o colaborador contatado, homologa o chamado de emergência e a escala é atualizada no PTRP com a tag `origem_escala = 'EMERGENCIA'`.

### CUJ 3: Comparecimento Não Planejado em Dia de Folga Compensatória (Portaria 671)
* **Given**: O colaborador Carlos tem uma `FOLGA_COMPENSATORIA` agendada para a terça-feira.
* **When**: Carlos comparece à base do provedor às 08:00 e registra seu ponto no registrador REP-P web.
* **Then**: 
  1. O REP-P aceita a marcação imediatamente com HTTP 200, gravando NSR e hash SHA-256 inalterados.
  2. O motor do PTRP detecta a batida e gera a ocorrência passiva `alerta_auditoria = 'BATIDA_EM_FOLGA_COMPENSATORIA'`.
  3. O supervisor recebe notificação no PTRP alertando que a folga compensatória foi invalidada pelo comparecimento do trabalhador, permitindo reagendar a folga ou direcionar para quitação como hora extra 100%.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. Visão Arquitetural & Clean Architecture (ADR-002 / ADR-003)

O módulo de escalas segue o padrão concêntrico com inversão de dependência estabelecido no Kairós:

```
[ Frontend: React 19 + TanStack Query ]
               │ (HTTP REST / JSON)
               ▼
[ Routers: backend/routers/escalas.py ] (FastAPI + RBAC)
               │ (DIP / Portas de Entrada)
               ▼
[ Core Domains: backend/domains/escalas.py ]
   ├── EscalasCalculationEngine (Motor Determinístico Puro)
   └── Validadores de Invariantes CLT (Art. 66, 67, 386, OJ 410)
               │ (DIP / Portas de Saída)
               ▼
[ Repositories: backend/repositories/sql_repositories.py ]
               │ (Dual Dialect: PostgreSQL / SQLite)
               ▼
[ Database: backend/database.py ]
```

```mermaid
sequenceDiagram
    autonumber
    actor Colab as Colaborador (App/Web)
    actor Sup as Supervisor (Painel Kairós)
    participant API as Router (FastAPI)
    participant Engine as EscalasCalculationEngine
    participant Repo as SqlEscalasRepository
    participant DB as Banco de Dados (Postgres/SQLite)

    Colab->>API: POST /api/escalas/solicitacoes (Pedido de folga no domingo)
    API->>Repo: Inserir solicitacao (Status: PENDENTE)
    Repo->>DB: INSERT INTO solicitacoes_escala
    DB-->>API: 201 Created

    Sup->>API: GET /api/escalas/substitutos-elegiveis?data=D&turno_id=T
    API->>Repo: Buscar histórico recente da equipe (últimos 35 dias)
    Repo-->>API: Lista de colaboradores e escalas cumpridas
    API->>Engine: avaliar_candidatos(equipe, data_alvo, turno_alvo)
    Note over Engine: Valida Art. 386 (Mulheres), Lei 10.101 (Homens),<br/>Art. 66 (11h) e OJ 410 (<= 6 dias consecutivos)
    Engine->>Engine: sugerir_dia_folga_compensatoria(substituto, semana)
    Engine-->>API: Lista ranqueada de substitutos + dia de folga sugerido
    API-->>Sup: 200 OK (Substituto recomendado + heatmap de capacidade)

    Sup->>API: POST /api/escalas/solicitacoes/{id}/homologar
    Note over API: Inicia Transação ACID com Lock Pessimista
    API->>Repo: Atualizar escalas atomicamente
    Repo->>DB: UPDATE solicitacoes_escala SET status='APROVADO'<br/>INSERT/UPDATE escalas_planejadas (Colab: FOLGA_CONCEDIDA)<br/>INSERT/UPDATE escalas_planejadas (Substituto: TRABALHO no domingo)<br/>INSERT/UPDATE escalas_planejadas (Substituto: FOLGA_COMPENSATORIA no dia X)
    DB-->>API: Commit Transação
    API-->>Sup: 200 OK (Escala atualizada em tempo real)
```

---

### 2. Modelo de Dados Relacional Dual-Dialect (PostgreSQL & SQLite)

O DDL abaixo preserva compatibilidade estrita entre PostgreSQL (produção) e SQLite (desenvolvimento/testes locais), conforme ADR-005:

```sql
-- 1. Migração Idempotente na tabela colaboradores
-- Adiciona dados fundamentais para auditoria trabalhista e regras de gênero
ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS genero VARCHAR(1) DEFAULT 'M';
ALTER TABLE colaboradores ADD COLUMN IF NOT EXISTS regra_escala_dominical TEXT DEFAULT 'AUTO';

-- 2. Tabela de Turnos de Trabalho Operacionais
CREATE TABLE IF NOT EXISTS turnos_trabalho (
    id SERIAL PRIMARY KEY, -- INTEGER PRIMARY KEY AUTOINCREMENT no SQLite
    empresa_id INTEGER NOT NULL,
    nome TEXT NOT NULL, -- 'Manhã', 'Tarde', 'Noite', 'Madrugada'
    horario_inicio TEXT NOT NULL, -- Formato 'HH:MM' (ex: '07:00')
    horario_fim TEXT NOT NULL,    -- Formato 'HH:MM' (ex: '15:20')
    duracao_minutos INTEGER NOT NULL DEFAULT 480,
    intervalo_minutos INTEGER NOT NULL DEFAULT 60,
    quorum_minimo INTEGER NOT NULL DEFAULT 4,
    cor_identificadora TEXT DEFAULT '#141CC9',
    ativo INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY(empresa_id) REFERENCES empresas(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_turnos_empresa_ativo ON turnos_trabalho(empresa_id, ativo);

-- 3. Tabela de Escalas Planejadas Diárias
CREATE TABLE IF NOT EXISTS escalas_planejadas (
    id SERIAL PRIMARY KEY,
    colaborador_id INTEGER NOT NULL,
    turno_id INTEGER NOT NULL,
    data TEXT NOT NULL, -- Formato 'YYYY-MM-DD'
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
    publicada INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id) ON DELETE CASCADE,
    FOREIGN KEY(turno_id) REFERENCES turnos_trabalho(id) ON DELETE RESTRICT,
    CONSTRAINT uq_escala_colab_data UNIQUE (colaborador_id, data)
);
CREATE INDEX IF NOT EXISTS idx_escalas_data_turno ON escalas_planejadas(data, turno_id);
CREATE INDEX IF NOT EXISTS idx_escalas_colab_data ON escalas_planejadas(colaborador_id, data);

-- 4. Tabela de Solicitações de Escala e Revezamento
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
    data_folga_compensatoria TEXT NULL, -- 'YYYY-MM-DD' na mesma semana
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

### 3. Motor de Domínio Puro (`backend/domains/escalas.py`)

O `EscalasCalculationEngine` opera como uma função pura sem dependência de banco de dados ou I/O, garantindo testabilidade determinística com pytest:

```python
class EscalasCalculationEngine:
    """
    Motor determinístico de validação legal e alocação de escalas (CLT / TST / Portaria 671).
    """

    @staticmethod
    def validar_candidato_substituto(
        candidato: dict,
        data_alvo: str, # 'YYYY-MM-DD'
        turno_alvo: dict,
        historico_escalas: list[dict]
    ) -> tuple[bool, list[str]]:
        """
        Valida se um colaborador pode assumir um plantão sem violar a legislação.
        Retorna (elegivel: bool, bloqueios_legais: list[str]).
        """
        bloqueios = []
        dt_alvo = datetime.strptime(data_alvo, "%Y-%m-%d").date()
        eh_domingo = dt_alvo.weekday() == 6

        genero = candidato.get("genero", "M").upper()
        regra = candidato.get("regra_escala_dominical", "AUTO")

        # 1. Validação Art. 386 CLT (Mulheres - Escala Quinzenal Estrita)
        deve_aplicar_386 = (regra == "QUINZENAL_ESTRITA") or (regra == "AUTO" and genero == "F")
        if eh_domingo and deve_aplicar_386:
            domingo_anterior = dt_alvo - timedelta(days=7)
            if any(e["data"] == str(domingo_anterior) and e["tipo_dia"] == "TRABALHO" for e in historico_escalas):
                bloqueios.append("CLT_ART_386: Escala quinzenal obrigatória para mulheres. Colaboradora trabalhou no domingo anterior.")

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

        # 4. Validação Art. 66 CLT (Descanso Interjornada de 11h)
        bloqueio_11h = EscalasCalculationEngine._validar_interjornada_11h(candidato, dt_alvo, turno_alvo, historico_escalas)
        if bloqueio_11h:
            bloqueios.append(bloqueio_11h)

        return (len(bloqueios) == 0, bloqueios)

    @staticmethod
    def sugerir_dia_folga_compensatoria(
        substituto_id: int,
        data_domingo: str,
        escalas_semana: list[dict],
        turnos_meta: dict[int, int] # turno_id -> quorum_minimo
    ) -> tuple[str, int]:
        """
        Identifica o melhor dia útil da mesma semana para a folga compensatória,
        selecionando o dia com maior folga/excedente de quórum.
        Retorna (data_sugerida: 'YYYY-MM-DD', margem_excedente: int).
        """
        dt_dom = datetime.strptime(data_domingo, "%Y-%m-%d").date()
        # Semana civil: segunda-feira anterior ao domingo
        inicio_semana = dt_dom - timedelta(days=6) # Segunda a Sábado
        candidatos_dia = []

        for offset in range(6): # 0 = Seg, 1 = Ter, 2 = Qua, 3 = Qui, 4 = Sex, 5 = Sab
            dia_atual = inicio_semana + timedelta(days=offset)
            dia_str = str(dia_atual)

            # Verifica se o substituto está escalado como TRABALHO neste dia
            escala_substituto = next((e for e in escalas_semana if e["colaborador_id"] == substituto_id and e["data"] == dia_str), None)
            if not escala_substituto or escala_substituto["tipo_dia"] != "TRABALHO":
                continue

            turno_id = escala_substituto["turno_id"]
            meta = turnos_meta.get(turno_id, 4)
            escalados_no_turno = sum(1 for e in escalas_semana if e["data"] == dia_str and e["turno_id"] == turno_id and e["tipo_dia"] == "TRABALHO")
            margem = escalados_no_turno - meta # Margem caso o substituto folgue

            if margem >= 0: # Não deixa o turno em déficit
                candidatos_dia.append((dia_str, margem))

        if not candidatos_dia:
            # Fallback seguro: Segunda-feira para obedecer OJ 410 TST
            return (str(inicio_semana), 0)

        # Escolhe o dia com maior sobra de quórum
        candidatos_dia.sort(key=lambda x: x[1], reverse=True)
        return candidatos_dia[0]
```

---

### 4. Contratos de API REST (FastAPI & Pydantic v2)

1. **`GET /api/escalas/heatmap`**
   * *Query Params:* `empresa_id: int`, `mes_ano: str` (ex: `2026-11`), `departamento: str`
   * *Response 200:* Grade de dias com contadores agregados por turno:
     ```json
     {
       "mes_ano": "2026-11",
       "departamento": "Suporte",
       "turnos": [
         { "id": 1, "nome": "Manhã", "horario": "07:00 - 15:20", "quorum_minimo": 4 }
       ],
       "grade": [
         {
           "data": "2026-11-15",
           "dia_semana": "DOMINGO",
           "turnos_status": [
             { "turno_id": 1, "escalados": 3, "quorum_minimo": 4, "deficit": true, "status": "ALERTA_DEFICIT" }
           ]
         }
       ]
     }
     ```
2. **`GET /api/escalas/substitutos-elegiveis`**
   * *Query Params:* `data: str`, `turno_id: int`
   * *Response 200:* Lista de substitutos ranqueados com elegibilidade e sugestão de folga compensatória:
     ```json
     {
       "data_alvo": "2026-11-15",
       "turno_id": 1,
       "candidatos": [
         {
           "colaborador_id": 42,
           "nome": "Pedro Alves",
           "genero": "M",
           "elegivel": true,
           "bloqueios": [],
           "sugestao_folga_data": "2026-11-18",
           "sugestao_folga_dia_semana": "QUARTA",
           "margem_excedente_dia_folga": 2
         },
         {
           "colaborador_id": 15,
           "nome": "Juliana Lima",
           "genero": "F",
           "elegivel": false,
           "bloqueios": [
             "CLT_ART_386: Escala quinzenal obrigatória para mulheres. Colaboradora trabalhou no domingo anterior."
           ],
           "sugestao_folga_data": null
         }
       ]
     }
     ```
3. **`POST /api/escalas/solicitacoes/{id}/homologar`**
   * *Payload:*
     ```json
     {
       "substituto_id": 42,
       "data_folga_compensatoria": "2026-11-18",
       "justificativa": "Homologação de troca com Pedro assumindo domingo e folgando na quarta-feira."
     }
     ```
   * *Response 200:* `{ "status": "APROVADO", "escalas_atualizadas": 3 }` (Transação atômica que marca a solicitação como aprovada, agenda a folga do titular, agenda o trabalho do substituto no domingo e a folga compensatória dele na quarta).

---

### 5. Frontend UI & Tooltips Jurídicos Contextuais (React 19 + Tailwind v4)

* **Diretório da Feature:** `frontend/src/features/escalas/`
  * `EscalaHeatmap.tsx`: Matriz interativa de dias do mês contra turnos operacionais. Indicador semafórico instrumental (Mint Emerald `#46C655`, Royal Blue `#141CC9`, GBSN Orange `#FF4800` com pulso em caso de déficit).
  * `HomologacaoDrawer.tsx`: Painel retrátil lateral acionado ao clicar em um turno com solicitação pendente. Exibe resumo do pedido, recomendação do motor e botão de 1 clique.
  * `LegalTooltip.tsx`: Componente de micro-card de transparência jurídica. Renderiza um badge discreto com ícone `?` que, ao receber hover, abre um popover com KaTeX e o texto literal da lei:
    * **CLT Art. 386:** *"Havendo trabalho aos domingos, será organizada uma escala de revezamento quinzenal, que favoreça o repouso dominical da mulher."*
    * **Lei 10.101/2000 Art. 6º:** *"O repouso semanal remunerado deverá coincidir, pelo menos uma vez no período máximo de quatro semanas, com o domingo..."*
    * **OJ 410 SDI-1 TST:** *"Viola o art. 7º, XV, da CF a concessão de repouso semanal remunerado após o 7º dia consecutivo de trabalho, importando no seu pagamento em dobro."*
    * **CLT Art. 66:** *"Entre 2 (duas) jornadas de trabalho haverá um período mínimo de 11 (onze) horas consecutivas para descanso."*

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Permuta Livre P2P (Troca Direta entre Atendentes sem Triagem Central)

* **Pros:** Maior autonomia inicial para os atendentes negociarem preferências de horário diretamente entre si.
* **Cons:** Alto risco de desfalque de quórum nos turnos de pico; possibilidade de conluio entre colaboradores gerando acúmulo desproporcional de banco de horas ou sobrecarga física; violação desatenta de descansos legais obrigatórios (Art. 66 e OJ 410) por desconhecimento da CLT.
* **Reason for Rejection:** *Rejected by author: Em centrais de atendimento e suporte técnico de ISP com quórum mínimo obrigatório, a troca não supervisionada compromete o SLA de atendimento aos clientes e gera passivos trabalhistas graves. A centralização no supervisor com apoio de um motor de recomendação inteligente garante equilíbrio entre flexibilidade e governança operacional.*

### Alternative B: Priorização do Dashboard de Custo Financeiro na Fase 1

* **Pros:** Visibilidade gerencial imediata em reais (R$) sobre o impacto orçamentário de horas extras e passivo de banco de horas.
* **Cons:** Exigiria persistência de dados salariais nominais no schema da tabela `colaboradores` ou integração de folha, criando atritos de privacidade (LGPD) e quebra de sigilo salarial entre supervisores operacionais e suas equipes.
* **Reason for Rejection:** *Rejected by author: A dor operacional mais premente dos supervisores de call center hoje é a perda massiva de tempo calculando escalas e gerindo folgas de fim de semana manualmente. Optou-se por postergar o dashboard financeiro para momento oportuno com modelo de governança e RBAC salarial segregado.*

### Alternative C: Concessão de Folga Compensatória em Semanas Diferentes do Domingo Trabalhado

* **Pros:** Maior flexibilidade no calendário mensal para escolher dias de menor movimento fora da semana do plantão.
* **Cons:** Violação frontal da Lei nº 605/49 e da jurisprudência consolidada da Súmula 146 do TST, que determinam que o trabalho em domingos e feriados não compensado na mesma semana deve ser pago em dobro (100%).
* **Reason for Rejection:** *Rejected by author: Conceder folga compensatória em semana distinta geraria passivo trabalhista automático de dobra salarial em fiscalizações do MTP e reclamatórias trabalhistas.*

--------------------------------------------------------------------------------

## Non-Functional Requirements

### Security & Privacy (LGPD & RBAC)
* **Controle de Acesso Baseado em Funções (RBAC):** Os endpoints de criação de escalas, homologação de solicitações e consulta de candidatos elegíveis são restritos estritamente às roles `gestor` e `admin`. Colaboradores comuns têm permissão exclusiva para submeter suas próprias solicitações (`POST /api/escalas/solicitacoes`) e visualizar sua própria escala publicada.
* **Minimização de Dados Sensíveis:** O motor de elegibilidade utiliza o atributo `genero` exclusivamente para aplicar a proteção afirmativa da escala quinzenal feminina (Art. 386 CLT), sem expor classificações em relatórios públicos.

### Performance & Latency
* **Tempo de Resposta do Motor de Elegibilidade:** A varredura de candidatos elegíveis para um turno (`GET /api/escalas/substitutos-elegiveis`) deve ser executada em menos de **100ms** para equipes de até 150 colaboradores, utilizando índices compostos em `escalas_planejadas(data, turno_id)` e `escalas_planejadas(colaborador_id, data)`.
* **Atomicidade Concorrente:** Bloqueio pessimista de linha (`SELECT FOR UPDATE` ou transaction advisory lock) garante isolamento serializável na homologação de escalas, impedindo que dois supervisores aloquem simultaneamente o mesmo colaborador para o mesmo turno.

### Rollout, Backward Compatibility & Rollback
* **Compatibilidade Retroativa com o Kairós Legado:** A introdução das tabelas `turnos_trabalho`, `escalas_planejadas` e `solicitacoes_escala` não altera as tabelas existentes de ponto (`marcacoes`, `espelho_mensal`). A coleta de ponto REP-P continua funcionando normalmente mesmo se nenhuma escala planejada estiver cadastrada (comportamento de fallback para a jornada diária padrão do colaborador).
* **Migração Idempotente:** A inclusão das colunas `genero` e `regra_escala_dominical` em `colaboradores` utiliza verificação idempotente (`ALTER TABLE ... ADD COLUMN IF NOT EXISTS`), compatível tanto com PostgreSQL quanto com SQLite.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Target Files to Create/Modify

#### 1. `backend/database.py` (Modify)
* **Type / Scope:** Infraestrutura de Persistência / Schema Relacional
* **Proposed Changes:** 
  * Adicionar migração idempotente na tabela `colaboradores` para colunas `genero VARCHAR(1) DEFAULT 'M'` e `regra_escala_dominical TEXT DEFAULT 'AUTO'`.
  * Adicionar DDL para criação das tabelas `turnos_trabalho`, `escalas_planejadas` e `solicitacoes_escala` compatível com PostgreSQL e SQLite.
  * Criar índices compostos: `idx_escalas_data_turno` em `(data, turno_id)`, `idx_escalas_colab_data` em `(colaborador_id, data)` e `idx_solicitacoes_status` em `(status, data_solicitada)`.

#### 2. `backend/domains/escalas.py` (Create)
* **Type / Scope:** Motor de Domínio Puro (Clean Architecture)
* **Proposed Changes:**
  * Implementar contratos Pydantic v2: `TurnoDTO`, `EscalaPlanejadaDTO`, `SolicitacaoEscalaDTO`, `CandidatoSubstitutoDTO`.
  * Implementar `EscalasCalculationEngine` com métodos determinísticos estáticos:
    * `validar_candidato_substituto`: checagem das 4 invariantes legais (Art. 386 CLT para mulheres, Lei 10.101/2000 para homens, OJ 410 TST para dias contínuos $\le 6$, e Art. 66 CLT para descanso de 11h).
    * `sugerir_dia_folga_compensatoria`: cálculo de margem de quórum por dia na mesma semana civil e escolha do dia ótimo.
    * `avaliar_impacto_quorum`: cálculo de postos ativos vs. meta de quórum do turno.

#### 3. `backend/core/ports.py` (Modify)
* **Type / Scope:** Arquitetura Concêntrica / Contratos de Interface (DIP)
* **Proposed Changes:**
  * Declarar a interface abstrata `EscalasRepositoryPort` contendo os métodos: `obter_turnos`, `obter_grade_mes`, `buscar_solicitacao_por_id`, `salvar_solicitacao`, `homologar_solicitacao_transacional` e `obter_historico_escalas_equipe`.

#### 4. `backend/repositories/sql_repositories.py` (Modify)
* **Type / Scope:** Repositório Relacional (Adapter de Banco)
* **Proposed Changes:**
  * Implementar a classe `SqlEscalasRepository` implementando `EscalasRepositoryPort`.
  * Implementar consultas otimizadas para busca de grade mensal em lote (evitando consultas $N+1$).
  * Implementar método `homologar_solicitacao_transacional` com bloqueio pessimista (`SELECT FOR UPDATE` no PostgreSQL e transação serializada no SQLite), garantindo atomicidade na gravação simultânea da aprovação e das 3 atualizações de escala (titular, substituto e folga compensatória).

#### 5. `backend/routers/escalas.py` (Create)
* **Type / Scope:** Roteador HTTP / API REST FastAPI
* **Proposed Changes:**
  * Criar endpoints documentados:
    * `GET /api/escalas/turnos`: listagem de turnos ativos.
    * `GET /api/escalas/heatmap`: grade agregada do mês com status de quórum por turno.
    * `GET /api/escalas/substitutos-elegiveis`: lista ranqueada de candidatos com validação CLT e dia sugerido para folga.
    * `POST /api/escalas/solicitacoes`: submissão de pedidos de folga/troca por colaboradores ou gestores.
    * `POST /api/escalas/solicitacoes/{id}/homologar`: aprovação com substituto e agendamento de folga (restrito a `gestor` e `admin`).
    * `POST /api/escalas/emergencia/alocar`: acionamento rápido de cobertura emergencial.

#### 6. `backend/main.py` (Modify)
* **Type / Scope:** Aplicação Principal FastAPI
* **Proposed Changes:**
  * Importar e registrar `escalas.router` com prefixo `/api/escalas` e tags `["Escalas e Revezamento"]`.

#### 7. `frontend/src/features/escalas/types.ts` (Create)
* **Type / Scope:** Tipagem TypeScript do Frontend
* **Proposed Changes:**
  * Tipos estritos: `Turno`, `EscalaDia`, `HeatmapResponse`, `SolicitacaoEscala`, `CandidatoSubstituto`, `StatusQuorum`.

#### 8. `frontend/src/features/escalas/api.ts` (Create)
* **Type / Scope:** Camada de Integração de Dados (TanStack Query v5)
* **Proposed Changes:**
  * Hooks reativos: `useEscalaHeatmap`, `useSubstitutosElegiveis`, `useCriarSolicitacao`, `useHomologarSolicitacao`.

#### 9. `frontend/src/features/escalas/EscalaHeatmap.tsx` (Create)
* **Type / Scope:** Componente de Interface Visual (React 19 + Tailwind CSS v4)
* **Proposed Changes:**
  * Grade matricial de dias do mês x turnos.
  * Células com telemetria semafórica (Emerald Mint `#46C655`, Royal Blue `#141CC9`, GBSN Orange `#FF4800` com pulso em caso de déficit).
  * Tipografia expressiva: `Syne` para títulos, `DM Mono` para contadores de quórum (`4/4`, `2/4 ⚠️`).

#### 10. `frontend/src/features/escalas/HomologacaoDrawer.tsx` (Create)
* **Type / Scope:** Componente Interativo de Decisão do Supervisor
* **Proposed Changes:**
  * Painel lateral retrátil (flyout drawer) exibindo a solicitação, justificativa, lista de substitutos elegíveis ranqueados e botão de homologação em 1 clique.

#### 11. `frontend/src/features/escalas/LegalTooltip.tsx` (Create)
* **Type / Scope:** Componente de Ergonomia e Transparência Jurídica
* **Proposed Changes:**
  * Micro-card em hover com ícone `?` exibindo o trecho oficial da legislação correspondente (Art. 386 CLT, Lei 10.101/2000, OJ 410 TST, Art. 66 CLT) estilizado no design system Kairós.

#### 12. `frontend/src/features/escalas/EmergenciaModal.tsx` (Create)
* **Type / Scope:** Modal de Despacho Operacional Rápido
* **Proposed Changes:**
  * Interface para acionamento emergencial de quórum em caso de faltas imprevistas, filtrando instantaneamente colaboradores em repouso legal de 11h.

#### 13. `tests/unit/test_escalas_engine.py` (Create)
* **Type / Scope:** Bateria de Testes Unitários de Domínio (pytest)
* **Proposed Changes:**
  * Teste 1: Bloqueio estrito de mulher em 2 domingos consecutivos (Art. 386 CLT).
  * Teste 2: Bloqueio de homem no 4º domingo do mês (Lei 10.101/2000).
  * Teste 3: Bloqueio por excesso de 6 dias contínuos de trabalho (OJ 410 TST).
  * Teste 4: Bloqueio de turno com menos de 11h de intervalo (Art. 66 CLT).
  * Teste 5: Seleção determinística do dia com maior folga de quórum para compensação na mesma semana.

#### 14. `tests/integration/test_escalas_api.py` (Create)
* **Type / Scope:** Bateria de Testes de Integração e Concorrência (pytest + httpx)
* **Proposed Changes:**
  * Testes de permissão RBAC (colaborador comum não pode homologar).
  * Teste de fluxo completo: submissão -> triagem -> homologação atômica.
  * Teste de concorrência com 2 homologações simultâneas no mesmo turno/substituto.

#### 15. `docs/designs/SITEMAP.md` (Modify)
* **Type / Scope:** Governança e Documentação Técnica
* **Proposed Changes:**
  * Registrar o documento `docs/designs/organizador-escalas-callcenter.md`.

---

### Verification Plan

* **Verificação de Compilação & Frontend Build:**
  ```bash
  cd frontend
  npm run build
  ```
  *Critério:* Compilação limpa sem erros de tipagem TypeScript ou quebra de bundles do Vite 6.
* **Execução dos Testes Automatizados (Backend):**
  ```bash
  pytest tests/unit/test_escalas_engine.py tests/integration/test_escalas_api.py -v
  ```
  *Critério:* 100% de sucesso nas asserções trabalhistas e de API.
* **Cobertura Mínima de Domínio:**
  ```bash
  pytest --cov=backend/domains/escalas tests/unit/test_escalas_engine.py
  ```
  *Critério:* Branch coverage superior a 90% no motor de cálculo.
* **Higiene do Banco e Idempotência:**
  ```bash
  python reset_ambiente.py
  ```
  *Critério:* Garantir que a migração de schema e carga inicial executem com sucesso no banco em estado pristino sem inconsistências fiscais.

--------------------------------------------------------------------------------

*Drafted with EGM*
