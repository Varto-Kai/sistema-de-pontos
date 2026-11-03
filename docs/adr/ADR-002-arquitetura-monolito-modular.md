# ADR 002: Arquitetura Monólito Modular (Modular Monolith)

**Status:** APROVADO  
**Data:** 2026-11-03  
**Decisores:** Time de Engenharia de Software & Arquitetura  
**Contexto do Projeto:** Tangerino Core - Sistema de Registro e Gestão de Ponto (Portaria MTP 671/2021 & LGPD)

---

## 1. Contexto e Análise Comparativa de Arquiteturas

Para o escopo de um sistema de ponto, gestão de escala e auditoria trabalhista, foram avaliados 3 estilos arquiteturais:

| Critério de Engenharia | Monólito Tradicional (Espaguete) | Microsserviços Distribuídos | Monólito Modular (Escolhido) |
| :--- | :--- | :--- | :--- |
| **Integridade do NSR (Portaria 671)** | Média (acoplamento desordenado) | Baixa / Complexa (exige 2-Phase Commit / Saga) | **Máxima (Transação ACID Local / Row Lock)** |
| **Isolamento de Domínios** | Baixa | Alta | **Alta (Módulos desacoplados com contratos)** |
| **Complexidade Operacional & DevOps** | Baixa | Altíssima (Kafka, Gateway, Service Mesh) | **Baixa (Único deploy/container)** |
| **Latência na Batida de Ponto** | Baixa | Média/Alta (saltos de rede) | **Ultra-baixa (Memória e DB local)** |
| **Velocidade do Ciclo SDD** | Rápida no início, insustentável depois | Lenta (muitos repositórios e contratos) | **Ótima (Monorepo testável end-to-end)** |

---

## 2. Decisão: Monólito Modular com Clean Architecture

Adota-se o padrão de **Monólito Modular**. O sistema é executado e implantado como uma unidade coesa, porém com fronteiras lógicas estritas e unidirecionais entre os domínios:

```mermaid
flowchart TD
    subgraph UI["Camada de Apresentação & API"]
        API["FastAPI Endpoints (Controllers)"]
        AUTH["Middleware RBAC / Security"]
    end

    subgraph DOMAINS["Domínios de Negócio (Monólito Modular)"]
        D1["Coleta REP-P<br/>(NTP, GPS Haversine, Hash SHA-256)"]
        D2["Motor Trabalhista CLT<br/>(Art. 58, 73, HE 50/100%, Banco)"]
        D3["PTRP / Tratamento<br/>(Ajustes, Atestados, Sigilo CID)"]
        D4["Fiscal & Fechamento<br/>(AFD Tipo 1, 7, 9, Folha)"]
        D5["Identidade & LGPD<br/>(Consentimento, RBAC)"]
    end

    subgraph INFRA["Camada de Persistência & Infraestrutura"]
        REPO["SQLAlchemy Repositories"]
        DB[(PostgreSQL / SQLite)]
    end

    API --> D1 & D2 & D3 & D4 & D5
    AUTH --> D5
    D1 & D2 & D3 & D4 & D5 --> REPO
    REPO --> DB
```

### Por que cada domínio é melhor estruturado no Monólito Modular:
1. **Domínio 1 — Coleta de Ponto (REP-P):**
   - Executa no mesmo ciclo transacional da gravação da batida, garantindo que o NSR incremente sequencialmente com lock pessimista (`SELECT FOR UPDATE`), sem risco de gap por timeout de rede ou fila assíncrona.
2. **Domínio 2 — Motor Trabalhista CLT:**
   - Domínio puro (*Pure Domain / POPO - Plain Old Python Objects*), sem dependências externas. Recebe horários brutos e regras de jornada e retorna cálculos exatos. Testável isoladamente via testes de unidade determinísticos.
3. **Domínio 3 — PTRP & Gestão de Equipe:**
   - Centraliza o fluxo de ajustes, aplicando regras de negócio essenciais como a **EC-002 (Anti-Auto-Aprovação de Gestores)** e o sigilo médico de CID para lideranças (LGPD Art. 11).
4. **Domínio 4 — Fiscal & Fechamento:**
   - Isolamento das regras do Ministério do Trabalho e Emprego (Portaria 671), permitindo atualizar layouts fiscais ou criar novos tipos de exportação de folha sem tocar no motor de coleta.
5. **Domínio 5 — Identidade & LGPD:**
   - Centraliza tokens JWT, controle de papéis (RBAC) e auditoria de consentimento biométrico.

---

## 3. Diretrizes de Governança
- **Proibição de Dependências Circulares:** Módulos de domínio não podem importar controladores de API.
- **Transações Atômicas:** Toda gravação de ponto deve gerar NSR, cálculo de hash e gravação no banco dentro da mesma transação. Se falhar qualquer etapa, ocorre `ROLLBACK` total.
