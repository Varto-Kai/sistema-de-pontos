# Event Sourcing & CQRS no Core Transacional: Indo Além do CRUD

* **Author:** Victor Lacerda (@Varto-Kai)
* **Status:** Finalized (Approved via /egm-draft)
* **Date:** 2026-11-13

--------------------------------------------------------------------------------

## Overview

O Kairós é um sistema de registro eletrônico de ponto (REP-P) e tratamento de jornada (PTRP) submetido a rigorosas exigências fiscais e regulatórias (Portaria MTP nº 671/2021 e CLT). Até então, com exceção da tabela de batidas brutas (`marcacoes`), partes críticas do ciclo de vida transacional da plataforma vinham sendo geridas através do modelo CRUD relacional tradicional, no qual registros têm seus estados sobrescritos no banco de dados via `UPDATE` ou removidos via `DELETE`.

Este documento estabelece o **Event Sourcing combinado a CQRS (Command Query Responsibility Segregation)** como diretriz arquitetural obrigatória para o **Core Transacional** do Kairós. No novo paradigma, o estado atual de qualquer agregado transacional deixa de ser a fonte primária da verdade e passa a ser derivado deterministicamente a partir de uma sequência ordenada de eventos de domínio imutáveis gravados em **streams dedicados por entidade** em um Event Store canônico (`event_store`).

## The Problem

A persistência baseada exclusivamente em CRUD cria vulnerabilidades graves em sistemas corporativos de ponto e compliance:

1. **Perda da Linhagem Factual e Histórica (State Mutation Blindness):** Quando uma linha de banco de dados sofre um `UPDATE` (por exemplo, um ajuste de horário marcado como `status = 'APROVADO'`), o estado anterior é destruído. Perde-se a sequência factual de transições intermediárias, impossibilitando auditorias forenses completas e enfraquecendo o princípio de não-repúdio exigido pela Portaria 671.
2. **Fragilidade em Recálculos Retroativos e Corrupção de Estado:** Na rotina de RH, eventos pretéritos ocorrem diariamente (ex: atestados médicos entregues com dias de atraso, retificações tardias de batidas, homologações extemporâneas). No modelo CRUD, recalcular o espelho de ponto e o saldo acumulado de banco de horas exige atualizar campos em múltiplas tabelas, com alto risco de descompasso, inconsistência e race conditions.
3. **Acoplamento entre Escrita Transacional e Modelos de Leitura:** Estruturas de dados otimizadas para processamento de transações ACID e validação de invariantes legais diferem daquelas necessárias para renderização de relatórios mensais e espelhos analíticos de alta performance. O CRUD força compromissos que degradam tanto a integridade da escrita quanto o desempenho de leitura.
4. **Falta de Padronização para Evolução de Domínios Complexos:** Novas features (como o motor de escalas de plantão, alocação de folgas compensatórias e bancos de horas multifatoriais) exigem transições de estado ricas em semântica de negócio. Tratá-las como simples atualizações de colunas reduz a expressividade do código e dispersa a lógica de negócio entre rotas e repositórios.

## Goals

* **G1 (Imutabilidade Factual no Core Transacional):** Proibir terminantemente operações de `UPDATE` e `DELETE` em agregados do Core Transacional (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas` e `core/escalas`), estabelecendo que qualquer transição de estado seja expressa por meio de um evento de domínio gravado em streams dedicados por entidade (`stream_id = {aggregate_type}-{id}`).
* **G2 (Event Store Canônico com Streams e Concorrência Otimista):** Implementar o Event Store com suporte a streams independentes por agregado, compatível com PostgreSQL 16 e SQLite, dotado de trava de integridade `UNIQUE(stream_id, version)` para garantir ordenação estrita e prevenção de colisões concorrentes via Optimistic Concurrency Control (OCC).
* **G3 (Validação de Invariantes Estrita na Fonte da Verdade):** Estabelecer como regra arquitetural inegociável que qualquer comando ou validação de regra de negócio crítica carregue o estado do agregado diretamente da stream do Event Store (Fonte da Verdade), blindando o domínio contra qualquer defasagem de consistência eventual em projeções.
* **G4 (CQRS com Projeções Especializadas):** Desacoplar a escrita da leitura utilizando Projections (consumidores) que transformam eventos em modelos de leitura otimizados para consulta rápida (espelhos consolidados, relatórios analíticos, índices de escala).
* **G5 (Otimização por Snapshots Periódicos):** Implementar armazenamento de snapshots periódicos (`aggregate_snapshots`) a cada $N$ eventos ou ao término de competências mensais, acelerando a reconstituição em memória do agregado sem a necessidade de reprocessar todo o histórico de eventos.
* **G6 (Event Replay e Time Travel Estratégicos):** Habilitar a capacidade de reconstruir estados passados em qualquer ponto no tempo (*Time Travel* para auditorias fiscais Portaria 671) e reprocessar eventos para correção de bugs ou aplicação retroativa de novas regras sindicais e legais (*Event Replay*).
* **G7 (Institucionalização Pétrea de Governança):** Atualizar formalmente a Constituição do projeto (`docs/CONSTITUICAO.md` e `.specify/memory/constitution.md`), as diretrizes de agentes (`AGENTS.md`) e publicar o `ADR-006: Event Sourcing & CQRS no Core Transacional`.
* **G8 (Contratos e Abstrações Base em Código):** Implementar contratos tipados e classes abstratas de domínio em `backend/core/events.py` (`DomainEvent`, `EventStorePort`, `SnapshotStorePort`, `AggregateRoot`).

## Non-Goals

* **NG1 (Event Sourcing Universal em Cadastros Estáticos):** Tabelas administrativas e de suporte (`empresas`, `cargos`, `departamentos`, `convites_usuario`, `configuracoes_sistema`) não adotarão Event Sourcing. Elas permanecem no modelo relacional/CRUD direto por não possuírem regras de linhagem temporal ou exigência de recálculo retroativo.
* **NG2 (Dependência Obrigatória de Infraestrutura Externa Proprietária):** Embora compatível conceitualmente com EventStoreDB e bancos de busca (ElasticSearch/MongoDB), o design padrão do monólito modular implementará o Event Store e as Projeções sobre a infraestrutura de dados já homologada (PostgreSQL 16 e SQLite), permitindo testes e deploy sem infraestrutura externa adicional.
* **NG3 (Migração Retroativa em Massa de Dados Históricos):** Registros já existentes no banco atual não serão convertidos retroativamente em eventos sintéticos. O Event Sourcing passa a ser exigido para todas as novas transações e novos agregados a partir da ativação do `event_store`.

## Open Questions

*Nenhuma pergunta em aberto. Todos os pilares da metodologia (Streams dedicados, CQRS, Validação na Fonte da Verdade, Snapshots, Event Replay e Time Travel) foram consolidados.*

## Critical User Journeys (CUJs)

### CUJ 1: Registro de Batida e Emissão de Evento no REP-P
* **Given**: O colaborador autenticado submete uma marcação de ponto via web ou app.
* **When**: A rota do REP-P processa a coleta com sucesso.
* **Then**:
  1. O agregado `Ponto` emite o evento `PontoRegistrado` contendo NSR sequencial, hash SHA-256 encadeado e telemetria GPS.
  2. O evento é persistido na stream dedicada `ponto-{colaborador_id}` no `event_store` com versão incrementada.
  3. O projetor de leitura atualiza a projeção `marcacoes` com os dados do comprovante.
  4. O comprovante do trabalhador é retornado imediatamente com HTTP 200.

### CUJ 2: Homologação de Ajuste de Ponto com Validação na Fonte da Verdade e Replay
* **Given**: O colaborador solicitou a inclusão de uma batida referente a 3 dias atrás.
* **When**: O gestor aciona a aprovação do ajuste no PTRP.
* **Then**:
  1. O Command Handler carrega o agregado `Ajuste` diretamente da stream `ajuste-{id}` do Event Store para validar invariantes (não auto-aprovação EC-002, prazo legal e estado pendente), ignorando projeções para eliminar riscos de eventual consistency.
  2. O agregado emite `AjusteHomologado`.
  3. O evento é persistido na stream com OCC (`expected_version`).
  4. Dispara-se o *Slice Replay*: o motor carrega a stream de eventos de jornada do colaborador desde a data do fato e recalcula as horas extras e banco de horas pelo `CalculationEngine` puro.
  5. As projeções de leitura (`espelho_mensal` e saldo de `banco_horas`) são atualizadas com o novo estado derivado.

### CUJ 3: Time Travel para Perícia Trabalhista e Fiscalização da Portaria 671
* **Given**: Um auditor fiscal do Ministério do Trabalho exige a reconstituição da folha e das marcações de um colaborador exatamente como estavam em 15 de abril de 2026.
* **When**: O administrador aciona a consulta com o parâmetro temporal `as_of = "2026-04-15T23:59:59Z"`.
* **Then**:
  1. O motor consulta o Event Store solicitando os eventos da stream do colaborador até o timestamp especificado (`Time Travel`).
  2. O agregado de ponto é reconstituído aplicando apenas os eventos ocorridos até aquela data/hora.
  3. O espelho e o relatório fiscal são gerados com exatidão forense, refletindo exatamente o que o sistema conhecia naquele instante histórico.


--------------------------------------------------------------------------------

## Technical Plan

### 1. Visão Arquitetural: 4 Pilares de Event Sourcing & CQRS no Monólito Modular

A arquitetura estabelece a separação estrita de responsabilidades entre Escrita (Event Store como Fonte da Verdade) e Leitura (Projeções Especializadas):

```
                       FLUXO DE COMANDO (ESCRITA IMUTÁVEL)
[ API Endpoint / Command ] 
             │
             ▼
[ Command Handler ]
             │ 1. Carrega Snapshot + Stream Recente (Fonte da Verdade)
             ▼
    [ AggregateRoot ] ──────────► Valida Invariantes & Emite [ DomainEvent ]
             │
             │ 2. Salva eventos com OCC na stream {tipo}-{id}
             ▼
  [ EventStorePort ] ──────────► [ event_store (PostgreSQL / SQLite) ]
             │
             │ 3. Notifica Consumidores de Projeção
             ▼
    [ ProjectionHandler ] ──────► [ Projeções Especializadas / Read Models ]
                                   (marcacoes, ajustes, espelho_mensal)
                                            ▲
                                            │
                       FLUXO DE CONSULTA (LEITURA RÁPIDA)
[ API Endpoint / Query ] ───────────────────┘ (Consultas Indexadas Diretas)
```

### 2. Pilar 1: Estrutura de Armazenamento em Streams Dedicadas

Cada entidade transacional possui sua própria **Stream Independente** identificada pela chave canônica `stream_id = f"{aggregate_type}-{aggregate_id}"` (ex: `colaborador-42`, `ajuste-108`, `escala-suporte-2026-11`). 

* **Isolamento de Concorrência:** Operações concorrentes em colaboradores distintos afetam streams distintas, eliminando gargalos de lock global.
* **Ordenação Estrita:** Dentro de cada stream, a coluna `version` inicia em `1` e cresce monotonicamente (`1, 2, 3...`).

```sql
-- 1. Tabela Canônica do Event Store (Fonte Primária da Verdade)
CREATE TABLE IF NOT EXISTS event_store (
    id SERIAL PRIMARY KEY, -- INTEGER PRIMARY KEY AUTOINCREMENT no SQLite
    stream_id VARCHAR(128) NOT NULL,     -- 'colaborador-42', 'ajuste-108'
    aggregate_type VARCHAR(64) NOT NULL, -- 'Colaborador', 'Ajuste', 'Ponto'
    aggregate_id VARCHAR(64) NOT NULL,   -- '42', '108'
    version INTEGER NOT NULL,            -- Versão sequencial na stream
    event_type VARCHAR(128) NOT NULL,    -- 'PontoRegistrado', 'AjusteHomologado'
    payload JSON NOT NULL,               -- Fato de negócio imutável
    metadata JSON NOT NULL,              -- { autor_id, correlation_id, ip, device }
    ocorrido_em TIMESTAMP NOT NULL,      -- Timestamp factual do acontecimento
    registrado_em TIMESTAMP NOT NULL,    -- Timestamp de persistência no sistema
    CONSTRAINT uq_event_store_stream_version UNIQUE (stream_id, version)
);

CREATE INDEX IF NOT EXISTS idx_event_store_stream 
    ON event_store(stream_id, version);

CREATE INDEX IF NOT EXISTS idx_event_store_timeline 
    ON event_store(aggregate_type, aggregate_id, ocorrido_em);
```

### 3. Pilar 2: Separação CQRS & Projeções Especializadas

* **Escrita Otimizada:** O Event Store grava apenas inserções append-only (`INSERT INTO event_store ...`), a operação mais rápida e menos sujeita a deadlocks em bancos relacionais.
* **Leitura Otimizada:** Os projetores escutam os eventos emitidos e atualizam modelos de leitura desnormalizados (`marcacoes`, `espelho_mensal`, `saldos_banco_horas`).
* **Regra Pétrea de Validação de Invariantes:** Ao executar um comando de escrita (ex: aprovação de ajuste, alocação de plantão), o Command Handler **JAMAIS** consulta a tabela de leitura/projeção para tomar decisões de validação. Ele hidrata o agregado diretamente a partir do Event Store, eliminando vulnerabilidades de consistência eventual.

### 4. Pilar 3: Otimização com Snapshots Periódicos

Para entidades de longa duração com centenas de eventos ao longo do ano (como a stream de jornada de um colaborador):
* O sistema cria um snapshot de estado consolidado a cada $N$ eventos (ex: a cada 50 eventos) ou no encerramento de cada competência mensal.
* **Hidratação Acelerada:** Para reconstruir o estado do agregado, o motor busca o snapshot mais recente na tabela `aggregate_snapshots` e aplica apenas os eventos ocorridos após a versão daquele snapshot:
  $$\text{Eventos Carregados} = \text{Eventos onde } \text{version} > \text{snapshot.version}$$

```sql
-- 2. Tabela de Snapshots Periódicos
CREATE TABLE IF NOT EXISTS aggregate_snapshots (
    stream_id VARCHAR(128) NOT NULL,
    version INTEGER NOT NULL,
    aggregate_type VARCHAR(64) NOT NULL,
    state_payload JSON NOT NULL,
    criado_em TIMESTAMP NOT NULL,
    PRIMARY KEY (stream_id, version)
);
CREATE INDEX IF NOT EXISTS idx_snapshots_latest 
    ON aggregate_snapshots(stream_id, version DESC);
```

### 5. Pilar 4: Event Replay & Time Travel

* **Event Replay (Recálculo e Correção):** Quando uma nova regra da CLT é promulgada, uma convenção sindical é atualizada retroativamente ou um bug em um projetor é corrigido, o sistema executa o reprocessamento de toda ou parte da stream de eventos através do motor determinístico puro (`CalculationEngine`), recriando as projeções sem alterar os eventos históricos.
* **Time Travel (Auditoria & Perícia Forense):** Para inspecionar o estado exato de um colaborador ou escala em um instante passado (por exemplo, no dia de uma fiscalização do Ministério do Trabalho), o método `get_stream(stream_id, to_timestamp=T)` carrega os eventos até aquele instante e reconstrói o estado histórico exato.

### 6. Contratos Base em Python (`backend/core/events.py`)

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol, Sequence, Optional


@dataclass(frozen=True)
class DomainEvent:
    """Contrato base imutável para eventos de domínio."""
    stream_id: str
    aggregate_type: str
    aggregate_id: str
    version: int
    event_type: str
    payload: dict[str, Any]
    metadata: dict[str, Any]
    ocorrido_em: datetime
    registrado_em: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class AggregateSnapshot:
    """Snapshot periódico de estado de um agregado."""
    stream_id: str
    version: int
    aggregate_type: str
    state_payload: dict[str, Any]
    criado_em: datetime = field(default_factory=datetime.utcnow)


class OptimisticConcurrencyError(Exception):
    """Lançada quando a versão esperada na stream diverge da versão persistida."""
    def __init__(self, stream_id: str, expected_version: int, actual_version: int):
        super().__init__(
            f"Conflito de concorrência na stream '{stream_id}': "
            f"versão esperada={expected_version}, versão encontrada={actual_version}"
        )
        self.stream_id = stream_id
        self.expected_version = expected_version
        self.actual_version = actual_version


class EventStorePort(Protocol):
    """Porta DIP do Event Store para escrita e leitura de streams."""
    def append_to_stream(
        self, 
        stream_id: str, 
        events: Sequence[DomainEvent], 
        expected_version: int
    ) -> None:
        """Persiste eventos na stream com verificação OCC."""
        ...

    def read_stream(
        self, 
        stream_id: str, 
        from_version: int = 1,
        to_version: Optional[int] = None,
        to_timestamp: Optional[datetime] = None
    ) -> list[DomainEvent]:
        """Lê eventos da stream com suporte a Time Travel (versão ou timestamp)."""
        ...


class SnapshotStorePort(Protocol):
    """Porta DIP para gerenciamento de snapshots periódicos."""
    def save_snapshot(self, snapshot: AggregateSnapshot) -> None:
        ...

    def get_latest_snapshot(self, stream_id: str) -> Optional[AggregateSnapshot]:
        ...


class AggregateRoot:
    """Classe base para raízes de agregação com suporte a Streams e Snapshots."""
    def __init__(self, aggregate_type: str, aggregate_id: str):
        self.aggregate_type = aggregate_type
        self.aggregate_id = aggregate_id
        self.stream_id = f"{aggregate_type}-{aggregate_id}"
        self.version: int = 0
        self._uncommitted_events: list[DomainEvent] = []

    def raise_event(self, event_type: str, payload: dict[str, Any], metadata: dict[str, Any], ocorrido_em: datetime) -> None:
        self.version += 1
        event = DomainEvent(
            stream_id=self.stream_id,
            aggregate_type=self.aggregate_type,
            aggregate_id=self.aggregate_id,
            version=self.version,
            event_type=event_type,
            payload=payload,
            metadata=metadata,
            ocorrido_em=ocorrido_em
        )
        self.apply(event)
        self._uncommitted_events.append(event)

    def apply(self, event: DomainEvent) -> None:
        handler = getattr(self, f"on_{event.event_type.lower()}", None)
        if handler:
            handler(event)

    def hydrate(self, events: Sequence[DomainEvent], snapshot: Optional[AggregateSnapshot] = None) -> None:
        """Hidrata o agregado a partir do snapshot mais recente + eventos incrementais."""
        if snapshot:
            self.restore_from_snapshot(snapshot)
            self.version = snapshot.version
        for event in events:
            self.version = event.version
            self.apply(event)
        self._uncommitted_events.clear()

    def restore_from_snapshot(self, snapshot: AggregateSnapshot) -> None:
        """Restaura o estado interno a partir do payload do snapshot."""
        pass

    def create_snapshot(self) -> AggregateSnapshot:
        """Serializa o estado atual para geração de snapshot."""
        raise NotImplementedError("Subclasses devem implementar create_snapshot")

    def get_uncommitted_events(self) -> list[DomainEvent]:
        return list(self._uncommitted_events)

    def clear_uncommitted_events(self) -> None:
        self._uncommitted_events.clear()
```


--------------------------------------------------------------------------------

## Alternatives Considered

### 1. EventStoreDB / NoSQL Proprietário vs. Event Store Nativo via Abstração de Porta (DIP)
* **Conceito:** Implantação de um cluster de EventStoreDB (banco nativo para streams de eventos) ou MongoDB/ElasticSearch para persistência de eventos e projeções.
* **Mecanismo:** O Kairós se comunicaria via gRPC com o EventStoreDB para append de eventos e via TCP/REST com MongoDB para leituras.
* **Condições sob as quais falha:** Embora o EventStoreDB seja a referência canônica para Event Sourcing de altíssima escala, impor uma dependência externa obrigatória de infraestrutura neste momento violaria o princípio de simplicidade do Monólito Modular (ADR-002) e impediria a execução de testes unitários determinísticos em SQLite in-memory no CI/CD.
* **Decisão:** *Adotada a arquitetura Ports & Adapters (ADR-003): o core depende exclusivamente de `EventStorePort` e `SnapshotStorePort`. O adaptador padrão `SqlEventStoreRepository` implementa a semântica canônica de streams sobre PostgreSQL 16 e SQLite. Caso a volumetria futura justifique, um adaptador para EventStoreDB poderá ser plugado sem qualquer alteração no código de domínio.*

### 2. Validação de Invariantes em Tabelas de Projeção vs. Validação na Fonte da Verdade (Stream)
* **Conceito:** Permitir que o Command Handler consulte tabelas relacionais de leitura (`ajustes`, `espelho_mensal`) para validar regras de negócio antes de emitir um novo evento.
* **Mecanismo:** `SELECT status FROM ajustes WHERE id = ?` para verificar se o ajuste já foi aprovado.
* **Condições sob as quais falha:** Caso a projeção sofra qualquer atraso de consistência eventual (*lag* de processamento) ou falha transitória de atualização, a rota de comando toma decisões com base em estado desatualizado, permitindo aprovações duplicadas, race conditions e violações da Portaria 671.
* **Decisão:** *Rejected by author: Regra pétrea de arquitetura estabelece que invariantes e regras críticas de negócio devem SEMPRE ser validadas hidratando o agregado diretamente a partir da sua Stream no Event Store (ou Snapshot + eventos posteriores). As Projeções existem exclusivamente para alimentar telas de consulta e relatórios.*

### 3. Reconstrução Integral de Eventos a Partir do Zero vs. Snapshots Periódicos
* **Conceito:** Reconstituir o estado do agregado aplicando sempre todos os eventos desde a versão 1, sem persistir estados intermediários.
* **Mecanismo:** Leitura completa de `event_store WHERE stream_id = ?` a cada comando de escrita.
* **Condições sob as quais falha:** Em sistemas de ponto eletrônico, um colaborador ativo há 3 anos acumula milhares de eventos de batida, intervalos e ocorrências. Carregar e aplicar 5.000 eventos a cada batida de ponto gera latência proibitiva e alto consumo de memória.
* **Decisão:** *Adotado o padrão de Snapshots Periódicos a cada N eventos e ao final de competências mensais, limitando a hidratação a no máximo N eventos.*

### 4. Event Sourcing Universal em Cadastros Administrativos
* **Conceito:** Aplicar Event Sourcing em entidades puramente referenciais e de apoio (como `empresas`, `cargos`, `departamentos`, `convites_usuario` e `configuracoes_sistema`).
* **Mecanismo:** Cada criação ou edição cadastral de um CNPJ geraria eventos no `event_store`.
* **Condições sob as quais falha:** Agrega complexidade desproporcional à manutenção de entidades com volume irrisório de alterações e sem dinâmica temporal.
* **Decisão:** *Rejected by author: Manter cadastros estáticos em CRUD relacional direto e restringir o Event Sourcing ao Core Transacional (onde há real necessidade de auditoria não-repudiável e recálculos de jornada).*

### 5. Log de Auditoria Passivo / CDC Mantendo CRUD Tradicional
* **Conceito:** Continuar executando `UPDATE` e `DELETE` nas tabelas principais, utilizando triggers de banco ou tabelas de histórico (*Audit Log*) para salvar o "antes e depois" das colunas modificadas.
* **Mecanismo:** Toda query de `UPDATE` dispara a inserção de um registro em `auditoria_mutacoes`.
* **Condições sob as quais falha:** O log de auditoria passivo apenas registra deltas de colunas (`status: 'PENDENTE' -> 'APROVADO'`), perdendo a semântica de intenção de negócio que gerou o fato. Não resolve a fragilidade de recálculos retroativos, pois o estado consolidado ainda foi sobrescrito e não pode ser reprocessado deterministicamente pelo motor puro de regras de jornada (CLT).
* **Decisão:** *Rejected by author: O log de auditoria relacional não substitui o Event Sourcing. Os eventos de domínio devem ser os donos primários da verdade histórica.*


--------------------------------------------------------------------------------

## Detailed Implementation Plan

Esta seção enumera todas as modificações, criações de arquivos e atualizações de governança necessárias para materializar a regra de desenvolvimento de Event Sourcing e CQRS no Kairós.

### 1. Lista Unificada de Execução & Arquivos Afetados

#### `backend/database.py` (Modificação)
* **Rationale:** Adicionar o DDL idempotente das tabelas `event_store` e `aggregate_snapshots` na função de inicialização do banco (`init_db`), assegurando compatibilidade estrita entre PostgreSQL 16 (produção) e SQLite (testes locais e desenvolvimento), incluindo índices de stream, versionamento e busca temporal.
* **Ações:**
  - Definir tabela `event_store` com chave única `UNIQUE(stream_id, version)`.
  - Definir tabela `aggregate_snapshots` com chave primária composta `(stream_id, version)`.
  - Criar índices para busca de eventos por stream e por data factual (`ocorrido_em`).

#### `backend/core/events.py` (Criação)
* **Rationale:** Módulo canônico no núcleo concêntrico do monólito que define os contratos de domínio, dataclasses imutáveis e protocolos de inversão de dependência (DIP) para todo o sistema.
* **Ações:**
  - Criar dataclasses imutáveis `DomainEvent` e `AggregateSnapshot`.
  - Criar a exceção de domínio `OptimisticConcurrencyError`.
  - Criar os protocolos estruturais `EventStorePort` e `SnapshotStorePort` via `typing.Protocol`.
  - Implementar a classe base `AggregateRoot` com ciclo de vida de eventos não persistidos (`raise_event`, `apply`, `hydrate`, `restore_from_snapshot`).

#### `backend/repositories/sql_event_store.py` (Criação)
* **Rationale:** Adaptador concreto de persistência que implementa os protocolos `EventStorePort` e `SnapshotStorePort` utilizando o cursor unificado `SQLAlchemyCompatCursor` do `backend/database.py`.
* **Ações:**
  - Implementar `append_to_stream` com verificação estrita de versão esperada (OCC) e tratamento de colisão.
  - Implementar `read_stream` com suporte a paginação de versão e filtros de Time Travel (`to_timestamp` e `to_version`).
  - Implementar `save_snapshot` e `get_latest_snapshot` para restauração rápida de agregados.

#### `docs/CONSTITUICAO.md` e `.specify/memory/constitution.md` (Modificação)
* **Rationale:** Institucionalização na Constituição do projeto como lei pétrea de engenharia de software para todos os ciclos de desenvolvimento (SDD).
* **Ações:**
  - Incluir a Cláusula V: *"Primazia do Evento sobre o Estado (Event Sourcing & CQRS no Core Transacional)"*.
  - Estabelecer a proibição explícita de `UPDATE` e `DELETE` no Core Transacional (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas`, `core/escalas`).
  - Formalizar a obrigação de validação de regras e invariantes exclusivamente na stream do Event Store (Fonte da Verdade), vedando validações de decisão em tabelas de projeção de leitura.

#### `AGENTS.md` (Modificação)
* **Rationale:** Atualização das diretrizes operacionais de governança obrigatórias para agentes e desenvolvedores que atuam no repositório.
* **Ações:**
  - Adicionar a Seção 5: *"Regra Obrigatória de Desenvolvimento: Event Sourcing no Core Transacional (Além do CRUD)"*.
  - Estabelecer o checklist de conformidade para novos pull requests e novas features transacionais.

#### `docs/adr/ADR-006-event-sourcing-cqrs-core-transacional.md` (Criação)
* **Rationale:** Registro formal da Decisão de Arquitetura (ADR) detalhando contexto, motivações regulatórias da Portaria 671, alternativas descartadas e consequências técnicas dos 4 pilares do Event Sourcing no Kairós.

#### `docs/designs/SITEMAP.md` (Modificação)
* **Rationale:** Catalogação do documento de design no mapa de arquitetura e designs técnicos do repositório.
* **Ações:**
  - Registrar a entrada para `docs/designs/event-sourcing-core-transacional.md` com autor, data, componentes e descrição.

#### `tests/unit/test_event_sourcing_core.py` (Criação)
* **Rationale:** Bateria de testes unitários automatizados em pytest cobrindo 100% dos fluxos de domínio e persistência do Event Store em memória (SQLite).
* **Ações:**
  - Testar ciclo de emissão e hidratação de agregados via stream.
  - Testar detecção de conflito de versão e disparo de `OptimisticConcurrencyError`.
  - Testar gravação e restauração de snapshots periódicos.
  - Testar reconstituição temporal forense (*Time Travel*).
  - Testar reprocessamento determinístico (*Event Replay*).
