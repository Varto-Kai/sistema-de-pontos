# Event Sourcing & CQRS no Core Transacional: Indo Além do CRUD

* **Author:** Victor Lacerda (@Varto-Kai)
* **Date:** 2026-11-13
* **Status:** Finalized Concept Brief (Aligned via /grill-me)

---

## Overview

O modelo tradicional de persistência CRUD (`CREATE`, `READ`, `UPDATE`, `DELETE`), onde registros de banco de dados têm seu estado sobrescrito continuamente, é insuficiente e arriscado para os domínios centrais do Kairós. Na gestão de ponto eletrônico corporativo, auditoria fiscal (Portaria MTP nº 671/2021) e cálculo de jornada sob a CLT, o estado atual de uma entidade não conta a história de como ela chegou até ali, dificulta auditorias de não-repúdio e torna recálculos retroativos frágeis e propensos a corrupção de dados.

Esta especificação estabelece o **Event Sourcing combinado a CQRS (Command Query Responsibility Segregation)** como regra pétrea de arquitetura e desenvolvimento para o Core Transacional do Kairós. Em vez de mutações diretas de tabelas via `UPDATE`, todo fato relevante de negócio é capturado como um evento de domínio imutável e append-only gravado em uma tabela canônica `event_store`. As tabelas relacionais passam a operar como projeções de leitura síncronas (Inline Projections), e eventos retroativos disparam recálculos determinísticos por janela temporal afetada (*Slice Replay*).

---

## Analysis & Decisions Aligned via /grill-me

### 1. Fronteira de Domínio (Escopo Híbrido)
* **Decisão:** Event Sourcing obrigatório exclusivamente para os agregados do **Core Transacional**:
  1. `core/coleta` (REP-P: batidas, sincronizações, NSR, hashes criptográficos);
  2. `core/ptrp_tratamento` (PTRP: solicitações de ajuste, aprovações, recusas, atestados médicos);
  3. `core/banco_horas` (créditos, débitos, compensações de banco de horas e horas extras);
  4. `core/escalas` (escalas planejadas, plantões, substituições e trocas de turno).
* **Fora de Escopo (CRUD Relacional Direto):** Entidades cadastrais e de suporte com ciclo de vida estático e sem exigência de histórico temporal ou auditoria forense: `empresas`, `cargos`, `departamentos`, `convites_usuario` e `configuracoes_sistema`.

### 2. Persistência Física do Event Store (Dual-Dialect & OCC)
* **Decisão:** Tabela canônica unificada `event_store` com suporte bidirecional PostgreSQL 16 (produção) e SQLite (desenvolvimento/testes locais sem dependências externas).
* **Schema Canônico:**
  ```sql
  CREATE TABLE IF NOT EXISTS event_store (
      id SERIAL PRIMARY KEY, -- INTEGER PRIMARY KEY AUTOINCREMENT no SQLite
      aggregate_type VARCHAR(64) NOT NULL, -- 'Ponto', 'Ajuste', 'BancoHoras', 'Escala'
      aggregate_id VARCHAR(64) NOT NULL,   -- ID do agregado (ex: colaborador_id ou marcacao_id)
      version INTEGER NOT NULL,            -- Versão sequencial estrita do aggregate root
      event_type VARCHAR(128) NOT NULL,    -- 'PontoRegistrado', 'AjusteAprovado', etc.
      payload JSON NOT NULL,               -- Dados canônicos do fato
      metadata JSON NOT NULL,              -- { autor_id, ip, device, correlation_id, timestamp_registro }
      ocorrido_em TIMESTAMP NOT NULL,      -- Momento factual em que o evento ocorreu
      registrado_em TIMESTAMP NOT NULL,    -- Momento transacional em que o evento foi gravado
      CONSTRAINT uq_event_store_aggregate_version UNIQUE (aggregate_type, aggregate_id, version)
  );
  CREATE INDEX IF NOT EXISTS idx_event_store_lookup ON event_store(aggregate_type, aggregate_id, version);
  CREATE INDEX IF NOT EXISTS idx_event_store_ocorrido ON event_store(aggregate_type, aggregate_id, ocorrido_em);
  ```
* **Controle de Concorrência Otimista (OCC):** A chave única `(aggregate_type, aggregate_id, version)` impede colisões e gravação de estados concorrentes sem locks de tabela excessivos.

### 3. Modelo de Leitura & Projeções (CQRS Síncrono Inline)
* **Decisão:** Consistência Imediata (*Strong Consistency*). A persistência do evento na `event_store` e a atualização das tabelas relacionais de projeção (`marcacoes`, `ajustes`, `espelho_mensal`, `escalas_planejadas`) ocorrem dentro da **mesma transação ACID**.
* **Benefício:** Elimina a latência de consistência eventual (*Eventual Consistency*), evita o overhead de workers assíncronos ou mensageria externa (como RabbitMQ/Kafka), e garante que qualquer consulta subsequente à gravação (`GET /api/ptrp/espelho`) já reflita o estado projetado atualizado.

### 4. Eventos Retroativos & Replay Determinístico (Slice Replay)
* **Decisão:** Quando um evento com efeito pretérito é registrado (ex: aprovação de atestado médico com data de 3 dias atrás ou inclusão de batida esquecida da semana anterior):
  1. O evento é gravado no `event_store` com `ocorrido_em = data_fato` e `registrado_em = now()`.
  2. O motor ativa o **Slice Replay**: carrega todos os eventos do colaborador a partir de `data_fato` até o dia atual.
  3. O motor de cálculo puro (`CalculationEngine`) recalcula as jornadas do intervalo deterministicamente.
  4. As projeções do espelho de ponto e do saldo do banco de horas são atualizadas em lote dentro da mesma transação.

### 5. Governança e Materialização no Repositório
* **Decisão:** Institucionalização integral através de:
  1. `docs/CONSTITUICAO.md` e `.specify/memory/constitution.md` (Princípio da Primazia do Evento sobre o Estado);
  2. `AGENTS.md` (Regra inviolável de desenvolvimento proibindo CRUD direto em tabelas do core transacional);
  3. `docs/adr/ADR-006-event-sourcing-cqrs-core-transacional.md` (ADR formal arquitetural);
  4. Documento de Design formal via `/egm-draft`;
  5. Implementação das classes e contratos base em Python: `backend/core/events.py` (`DomainEvent`, `EventStorePort`, `AggregateRoot`).
