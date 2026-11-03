# ADR 001: Definição da Stack Tecnológica e Critérios de Eficiência

**Status:** APROVADO  
**Data:** 2026-11-03  
**Decisores:** Time de Engenharia de Software & Arquitetura  
**Contexto do Projeto:** Tangerino Core - Sistema de Registro e Gestão de Ponto (Portaria MTP 671/2021 & LGPD)

---

## 1. Contexto e Problema de Engenharia

Sistemas de ponto eletrônico corporativos possuem requisitos atípicos no desenvolvimento web convencional:
1. **Rigor Matemático & Jurídico:** Interpretação diária e mensal da CLT (Art. 58 tolerância de 10 min, Art. 73 hora ficta noturna de 52m30s, Art. 71 intervalos intrajornada, horas extras 50% e 100%, e banco de horas acumulativo).
2. **Conformidade Fiscal com a Portaria 671/2021:** Geração de arquivos posicionais textuais estritos (AFD Tipo 1, 7 e 9) com assinatura digital SHA-256 encadeada por empregador e colaborador, além de exigência legal de Número Seqüencial de Registro (NSR) ininterrupto e sem colisões.
3. **Performance & Simplicidade de Manutenção:** Dashboard utilitário para decisão rápida de gestores em menos de 1 segundo, sem complexidade desnecessária de pipelines de compilação ou dependências externas frágeis.

---

## 2. Decisão Técnica da Stack

### A. Backend & Runtime: Python 3.12 + FastAPI
- **Por que é eficiente:**
  - **Manipulação Numérica e Criptográfica Nativa:** Python possui excelente manipulação nativa de `datetime`, `timedelta`, `hashlib.sha256` e strings posicionais codificadas em UTF-8/ASCII sem overhead de conversão de tipos de baixo nível.
  - **Tipagem Estática e Validação via Pydantic:** Os contratos de API e modelos de entrada são validados estritamente em tempo de compilação/execução, eliminando injeções maliciosas e dados corrompidos.
  - **Assincronismo Nativo (ASGI/Uvicorn):** Alta taxa de requisições concorrentes com baixo consumo de memória, ideal para horários de pico (início e fim de turno).

### B. Persistência & Banco de Dados: PostgreSQL (com Camada de Abstração SQLAlchemy / SQLite Local)
- **Por que é eficiente:**
  - **Garantia Transacional ACID Estrita:** A geração do NSR da Portaria 671 exige isolamento transacional para impedir que duas batidas simultâneas recebam o mesmo sequencial ou quebrem o encadeamento de hashes SHA-256.
  - **Camada ORM/Core com SQLAlchemy:** Permite rodar testes automatizados de integração com SQLite em memória (execução em milissegundos sem infraestrutura externa) enquanto garante PostgreSQL em produção com particionamento mensal por data e suporte nativo a JSONB (para telemetria de GPS e biometria).

### C. Frontend: Vanilla JavaScript Moderno (ES6+) + Tailwind CSS
- **Por que é eficiente:**
  - **Zero Build Overhead:** Elimina a complexidade de `npm`, `node_modules` pesados, Webpack/Vite bundlers e falhas de compatibilidade de ambiente.
  - **Carregamento Instantâneo:** A aplicação é servida diretamente pelo FastAPI como arquivos estáticos puros, com tempo de primeiro carregamento (FCP) inferior a 100ms.
  - **Design Utilitário & Responsivo:** O Tailwind CSS garante um dashboard proporcional a qualquer formato de tela (Full-Width fluido) sem CSS espaguete.

---

## 3. Consequências e Trade-offs

- **Positivas:**
  - Ciclo de feedback instantâneo no desenvolvimento e testes unitários/integrados.
  - Zero dependências de Node.js no ambiente de produção ou CI/CD do servidor.
  - Código do motor trabalhista limpo, determinístico e auditável por peritos trabalhistas.
- **Negativas / Mitigações:**
  - Interfaces extremamente complexas com múltiplos micro-estados exigem disciplina na organização do código JavaScript. **Mitigação:** Estrutura modular em `frontend/` dividida por telas e serviços, com isolamento de responsabilidades.
