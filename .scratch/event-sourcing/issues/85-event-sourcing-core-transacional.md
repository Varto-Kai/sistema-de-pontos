# TASK-084: Institucionalizar Event Sourcing & CQRS no Core Transacional (Além do CRUD)

Status: closed
Type: task

## Contexto & Objetivos
Implementação da regra fundamental de Event Sourcing & CQRS nas diretrizes de arquitetura, governança constitucional e contratos base do Kairós.

## Entregas Realizadas
1. `docs/designs/event-sourcing-core-transacional.md` e atualização de `docs/designs/SITEMAP.md`
2. `docs/adr/ADR-006-event-sourcing-cqrs-core-transacional.md`
3. `docs/CONSTITUICAO.md` e `.specify/memory/constitution.md` (Cláusula V)
4. `AGENTS.md` (Regra 5)
5. `backend/database.py` (DDL de `event_store` e `aggregate_snapshots`)
6. `backend/core/events.py` (DomainEvent, AggregateSnapshot, EventStorePort, SnapshotStorePort, AggregateRoot)
7. `backend/repositories/sql_event_store.py` (SqlEventStoreRepository)
8. `tests/test_event_sourcing_core.py` (Testes automatizados cobrindo os 4 pilares)
