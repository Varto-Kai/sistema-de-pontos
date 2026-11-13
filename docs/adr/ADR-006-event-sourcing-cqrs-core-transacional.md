# ADR 006: Event Sourcing & CQRS no Core Transacional (Além do CRUD)

**Status:** APROVADO  
**Data:** 2026-11-13  
**Decisores:** Victor Lacerda (@Varto-Kai) & Time de Arquitetura  
**Contexto do Projeto:** Kairós Core - Sistema de Registro e Gestão de Ponto (Portaria MTP 671/2021 & CLT)

---

## 1. Contexto do Negócio e Limitações do CRUD Tradicional

O Kairós opera em um domínio regulatório e fiscal rigoroso (Portaria MTP nº 671/2021 e CLT), onde a imutabilidade das marcações e a transparência das ocorrências são exigências legais indispensáveis. Enquanto o módulo de coleta bruta (REP-P) já operava de forma imutável com encadeamento SHA-256 e NSR sequencial, os domínios de tratamento de ponto (PTRP: ajustes, abonos, atestados, banco de horas e gestão de escalas) eram geridos sob o modelo CRUD tradicional relacional.

A manipulação de estado via `UPDATE` e `DELETE` no banco relacional apresentou limitações graves:
1. **Destruição da Linhagem Factual (*State Mutation Blindness*):** Ao sobrescrever o registro de um ajuste com `status = 'APROVADO'`, perde-se o histórico auditável de transições intermediárias.
2. **Fragilidade em Recálculos Retroativos:** Fatos pretéritos (ex: atestados médicos entregues com dias de atraso ou retificação de batidas esquecidas) exigiam mutações em cascata no espelho mensal e saldo de banco de horas, gerando riscos de inconsistência e race conditions.
3. **Acoplamento entre Escrita Transacional e Modelos de Leitura:** A mesma tabela relacional precisava atender à validação de invariantes estritos e à leitura performática de relatórios analíticos.

---

## 2. Decisão Arquitetural: 4 Pilares de Event Sourcing & CQRS

Decidiu-se adotar o **Event Sourcing combinado a CQRS (Command Query Responsibility Segregation)** como padrão arquitetural obrigatório para o **Core Transacional** (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas` e `core/escalas`), mantendo cadastros estáticos (`empresas`, `cargos`, `configuracoes_sistema`) em CRUD relacional direto.

A implementação é estruturada sobre 4 pilares fundamentais:

### Pilar 1: Estrutura de Armazenamento em Streams Dedicadas (Fonte da Verdade)
- O Event Store é a **única fonte primária da verdade** para entidades do core transacional.
- Os eventos são organizados em **streams dedicadas por entidade** identificadas por `stream_id = f"{aggregate_type}-{aggregate_id}"` (ex: `colaborador-42`, `ajuste-108`, `escala-suporte-2026-11`).
- O controle de concorrência é otimista (OCC), imposto pela chave única `UNIQUE(stream_id, version)`.

### Pilar 2: Separação CQRS & Validação Estrita na Fonte da Verdade
- **Escrita:** Otimizada exclusivamente para inserções append-only (`INSERT INTO event_store`).
- **Leitura (Projeções):** Modelos desnormalizados e indexados (`marcacoes`, `ajustes`, `espelho_mensal`) são atualizados de forma síncrona/inline ou via consumidores dedicados.
- **Cláusula Pétrea de Invariantes:** Toda validação de regra de negócio crítica e execução de comandos **DEVE carregar o estado do agregado diretamente da stream do Event Store** (Fonte da Verdade). É estritamente proibido tomar decisões de comando baseando-se em tabelas de projeção de leitura sujeitas a inconsistências temporárias.

### Pilar 3: Otimização com Snapshots Periódicos
- Para agregados de ciclo de vida longo com centenas de eventos acumulados, o sistema persiste snapshots periódicos de estado consolidado em `aggregate_snapshots` a cada $N$ eventos (ex: 50 eventos) ou no encerramento de cada competência mensal.
- A hidratação do agregado carrega o snapshot mais recente e aplica apenas os eventos com `version > snapshot.version`.

### Pilar 4: Vantagens Estratégicas (Event Replay & Time Travel)
- **Event Replay:** Capacidade de reprocessar a stream de eventos através do motor determinístico puro (`CalculationEngine`) para recalcular espelhos e banco de horas retroativamente em decorrência de novas convenções sindicais ou correções de software.
- **Time Travel:** Capacidade de reconstituir o estado exato de qualquer colaborador ou escala em um timestamp específico do passado (`get_stream(stream_id, to_timestamp=T)`), atendendo a fiscalizações do MTP e perícias judiciais com exatidão forense.

---

## 3. Consequências e Governança

### Consequências Positivas:
- **Auditoria Plena e Não-Repúdio:** Nenhuma transição de estado é perdida; cada evento possui timestamp real de ocorrência, timestamp de registro e metadados de autoria.
- **Resiliência a Mudanças Regulatórias:** Replays retroativos permitem recalcular regras de jornada sem corromper a base histórica.
- **Desempenho de Escrita:** Appends sequenciais eliminam contenção de locks de tabela e deadlocks em operações de ponto concorrentes.

### Restrições e Cuidados de Engenharia:
- **Proibição de UPDATE/DELETE:** Nenhum novo caso de uso no core transacional pode emitir queries de mutação direta nas tabelas do core.
- **Versionamento de Schemas de Eventos:** Eventos já gravados são imutáveis; alterações de contratos de eventos devem ser tratadas por migração de projetores ou mapeamento de compatibilidade *upcasting*.
- **Ports & Adapters (DIP):** O domínio interage apenas com `EventStorePort` e `SnapshotStorePort`, desacoplado de implementações concretas (PostgreSQL, SQLite ou futuro EventStoreDB).
