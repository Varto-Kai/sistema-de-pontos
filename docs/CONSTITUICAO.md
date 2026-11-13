# Constituição do Sistema de Ponto Eletrônico (Tangerino Core)
<!-- Espelho canônico de .specify/memory/constitution.md -->

> Consulte a versão oficial e ativa em [.specify/memory/constitution.md](file:///c:/Users/victor.lacerda/Documents/DEV/Sistema%20de%20Pontos/.specify/memory/constitution.md)

---

## 1. Princípios Invioláveis de Arquitetura & Governança

### I. Primazia da Especificação e Rigor do Ciclo SDD (Regra de Ouro Irredutível)
Todo desenvolvimento no projeto obedece rigorosamente às 7 etapas do ciclo Spec-Driven Development (SDD):
1. **Constituição (`constitution.md`):** Leis pétreas de arquitetura, stack e segurança.
2. **Especificação (`spec.md`):** Definição clara do que e por que construir, requisitos numerados e casos de borda.
3. **Clarificação (🔒 Portão de Qualidade 1):** Resolução de ambiguidades via `/grill-me` gravadas no documento.
4. **Plano Técnico (`plan.md`):** Arquitetura, contratos e estratégia de implementação.
5. **Tarefas (`tasks.md`):** Decomposição em tarefas atômicas e rastreáveis.
6. **Análise Cruzada (🔒 Portão de Qualidade 2):** Verificação de zero contradições antes do código.
7. **Implementação & Convergência (`implement` / `converge`):** Execução do código e validação por testes automatizados.

> **Circuit Breaker:** É proibido criar código de produção ou testes de novas features sem aprovação prévia nos Portões 1 e 2. Qualquer desvio ativa o alerta de governança e é imediatamente revertido.

### II. Conformidade Regulatória Rigorosa (Portaria MTP nº 671/2021)
1. **Imutabilidade e Não-Repúdio:** Marcações brutas são imutáveis (proibido `UPDATE` ou `DELETE` no registro de batida). Correções são tratadas exclusivamente via `ajustes` auditados.
2. **Encadeamento Criptográfico SHA-256:** Registro Tipo 7 calcula o hash com encadeamento estrito do hash da batida anterior (`hash_anterior` -> `hash_atual`).
3. **NSR Ininterrupto:** O Número Seqüencial de Registro é estritamente crescente e sem gaps por empregador, protegido por transação ACID local com lock pessimista.
4. **Auditoria Total:** Toda ação administrativa (gestor/RH/admin) registra autor, timestamp, motivo legal (ex: Art. 473 CLT) e trilha de auditoria indelével.

### III. Proteção de Dados e Privacidade (LGPD - Lei nº 13.709/2018)
1. **Minimização de Dados Sensíveis:** Fotos e biometria facial são tratadas com sigilo restrito para autenticação.
2. **Mascaramento de Dados:** Relatórios operacionais e dashboards exibem dados mascarados (ex: CPF `***.456.789-**`).
3. **Sigilo Médico Restrito (LGPD Art. 11):** Diagnósticos e códigos CID anexados a atestados são restritos à Medicina do Trabalho/RH; gestores imediatos visualizam apenas a condição de homologação/abono de horas.
4. **Direito do Titular:** Registro formal e auditável de aceite do Termo de Consentimento antes do uso da biometria e geolocalização.

### IV. Segregação de Funções e Controle de Acesso (RBAC)
- **Colaborador (Usuário Comum):** Bater ponto próprio, visualizar comprovantes pessoais, assinar espelho de ponto próprio e solicitar ajustes com justificativa.
- **Gestor:** Visualizar liderados diretos, auditar pendências em 1 clique, acompanhar banco de horas da equipe e escala diária. **EC-002: Bloqueio estrito de auto-aprovação de ponto.**
- **Administrador (RH / DP):** Gestão corporativa de empresas e escalas, exportação oficial do AFD Portaria 671 (auditoria fiscal), integração de folha e auditoria geral.

### V. Primazia do Evento sobre o Estado (Event Sourcing & CQRS no Core Transacional - ADR 006)
1. **Proibição Estrita de Mutação Direta no Core:** As entidades do Core Transacional (`core/coleta`, `core/ptrp_tratamento`, `core/banco_horas` e `core/escalas`) são imutáveis. É terminantemente proibido o uso de `UPDATE` ou `DELETE` como mecanismo de persistência de estado destas entidades.
2. **Streams Dedicadas como Única Fonte da Verdade:** Todo fato relevante de negócio é persistido como um evento de domínio imutável em streams dedicadas por entidade (`stream_id = {aggregate_type}-{id}`) na tabela canônica `event_store`, protegida por controle de concorrência otimista (OCC).
3. **Validação Inegociável na Fonte da Verdade:** Toda validação de invariantes e execução de comandos deve carregar o estado do agregado diretamente da stream do Event Store (ou snapshot mais recente + eventos posteriores). É expressamente proibido tomar decisões de comando a partir de tabelas de projeção de leitura.
4. **Projeções e Replay:** Modelos de leitura são desnormalizados e derivados (CQRS). Recálculos retroativos e auditorias fiscais (Portaria 671) devem ser operados via *Time Travel* e *Event Replay* com motores determinísticos puros.

---

## 2. Stack Tecnológica Homologada (ADR 001)

| Camada | Tecnologia | Justificativa de Engenharia |
| :--- | :--- | :--- |
| **Backend & Runtime** | **Python 3.12 + FastAPI** | Suporte matemático e nativo para cálculos CLT complexos, strings/bytes posicionais do AFD 671 e validação estrita com Pydantic. |
| **Persistência & DB** | **PostgreSQL (com SQLAlchemy / SQLite dev)** | Transações ACID estritas para NSR sequencial, suporte JSONB e particionamento mensal, com facilidade de testes locais via SQLite. |
| **Frontend** | **Vite + React 19 + TypeScript + Tailwind CSS** | Arquitetura modular por domínios (Feature-Based), tipagem estática ponta a ponta com Pydantic, TanStack Query, Zustand para estado local/offline e bundling otimizado via Vite servido pelo FastAPI. |
| **Segurança & Auth** | **JWT (HS256) + PBKDF2-HMAC-SHA256** | Autenticação stateless com separação estrita de claims e expiração curta de tokens. |

---

## 3. Arquitetura: Monólito Modular (ADR 002)

O sistema adota o padrão de **Monólito Modular com Clean Architecture**, dividido nos seguintes domínios independentes:
1. `core/coleta`: Servidor autoritativo NTP, validação Geofence Haversine, simulação facial e geração de NSR com hash SHA-256 encadeado.
2. `core/motor_trabalhista`: Motor CLT puro e determinístico (Art. 58 tolerância 10 min, Art. 73 hora ficta noturna, horas extras 50%/100%, banco de horas).
3. `core/ptrp_tratamento`: Gestão de ocorrências, abonos, atestados, sigilo CID e anti-auto-aprovação (EC-002).
4. `core/fiscal_fechamento`: Espelho de ponto, assinatura digital do colaborador, AFD oficial Portaria 671 e integração de folha.
5. `core/seguranca_lgpd`: Autenticação, RBAC, mascaramento de CPF e consentimento LGPD.
