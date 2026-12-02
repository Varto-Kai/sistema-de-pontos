# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

1. **Colaboradores / Trabalhadores:** Precisam registrar o ponto de forma ágil, segura e sem atrito em qualquer turno (comercial, flexível ou noturno/12x36), consultar saldo de horas e banco de horas diário/mensal, acompanhar comprovantes assinados com hash SHA-256 e solicitar eventuais ajustes/abonos ao RH.
2. **Gestores de RH / DP:** Monitoram presença e pontualidade em tempo real, tratam inconsistências no espelho de ponto (PTRP), analisam atestados médicos e pedidos de ajuste com sigilo de dados sensíveis (LGPD) e gerenciam escalas.
3. **Administradores e Auditores Fiscais:** Responsáveis pelo fechamento e reabertura de competências mensais, auditoria de integridade da cadeia de registros (NSR sem saltos e encadeamento criptográfico SHA-256) e emissão de arquivos fiscais oficiais (AFD tipos 1, 7 e 9, e AEJ).

## Product Purpose

O **Kairós** é um sistema corporativo e de alta integridade para **registro eletrônico de ponto por programa (REP-P)** e **programa de tratamento de registro de ponto (PTRP)**. Seu propósito é eliminar riscos trabalhistas e operacionais ao automatizar cálculos complexos de jornada (tolerâncias CLT Art. 58, intrajornada Art. 71, adicional noturno e hora ficta Art. 73, banco de horas e horas extras), garantindo compliance legal absoluto perante a Portaria MTP nº 671/2021 e a LGPD.

## Positioning

Diferente de sistemas legados ou plataformas genéricas de RH, o Kairós implementa um **ledger criptográfico com rastreabilidade fiscal estrita (REP-P genuíno)**: cada batida de ponto gera uma cadeia ininterrupta com Número Sequencial de Registro (NSR) e hash SHA-256 à prova de adulteração. Além disso, garante a cláusula pétrea de coleta livre e irrestrita (Portaria 671), impedindo bloqueios arbitrários de registro enquanto oferece interface moderna e auditabilidade instantânea.

## Operating Context

- **Ambiente de Trabalho Híbrido e Presencial:** Estações desktop, navegadores web em tablets ou quiosques corporativos com suporte a conexão instável/sincronização offline.
- **Ciclos e Rituais Operacionais:**
  - Registro de batidas diárias (entrada, intervalos de refeição e saída);
  - Tratamento diário/semanal de inconsistências pela gestão de RH;
  - Fechamento mensal de competência para alimentação da folha de pagamento;
  - Auditorias periódicas ou fiscalizações do Ministério do Trabalho.

## Capabilities and Constraints

- **Conformidade Portaria MTP nº 671/2021:**
  - Coleta livre e irrestrita (Art. 74 e 80): o sistema jamais bloqueia, condiciona ou recusa a marcação do colaborador por regra de horário ou tolerância (HTTP 200 sempre com alertas passivos de auditoria).
  - Exportação fiscal padronizada: geração de arquivos oficiais AFD (Arquivo Fonte de Dados) e AEJ (Arquivo Eletrônico de Jornada).
  - Integridade criptográfica: encadeamento SHA-256 entre registros e emissão imediata do Comprovante de Registro de Ponto do Trabalhador.
- **Motor de Cálculo Trabalhista (CalculationEngine):**
  - Tolerância de 5 minutos por batida e limite de 10 minutos diários (CLT Art. 58 § 1º);
  - Intervalos intrajornada mínimos (CLT Art. 71);
  - Adicional noturno e hora ficta reduzida de 52m30s (22h às 05h, CLT Art. 73);
  - Banco de horas e segregação de horas extras a 50% e 100%.
- **Segurança & LGPD:**
  - Controle de acesso granular baseado em papéis (RBAC: `COLABORADOR`, `GESTOR`, `ADMIN`);
  - Proibição de armazenamento de credenciais/senhas em texto plano no cliente;
  - Sigilo de dados médicos sensíveis (ocultação de CID em atestados na triagem padrão).

## Brand Commitments

- **Identidade:** Kairós (Tempo oportuno / Modern HR & Telemetry SaaS inspirado na plataforma Flit).
- **Diretriz de Design & UX:** Interface profissional anti-"AI slop", navegação superior fluida (Top Dynamic Action Bar com relógio atômico ao vivo), cartões de alta precisão (`rounded-3xl` / `rounded-2xl`), anéis de progresso (Donut SVG) e gráficos executivos.
- **Tipografia:** `Manrope` (Display, Marca, Interface e Navegação — pesos 400 a 800) e `Fira Code` (Registros Fiscais, NSR, NTP e Hashes SHA-256).
- **Paleta Dominante (Deep Oceanic Cyan):**
  - **Acento Primário:** Nordic Cyan (`#0284C7` / `#38BDF8` / `#0EA5E9`)
  - **Bases & Superfícies:** Deep Oceanic Midnight (`#0A101D`) / Canvas Claro (`#F8FAFC`) / Cards (`#FFFFFF` no claro, `#0D1524` e `#131E33` no escuro)
  - **Bordas & Estrutura:** Oceanic Border (`#1E2D44`) / Slate 200 (`#E2E8F0`)
  - **Semântica:** Soft Emerald (`#10B981`), Amber Muted (`#F59E0B`), Rose (`#F43F5E`)
- **Temas:** Suporte nativo e fluido a Modo Claro e Modo Escuro Deep Oceanic Cyan.

## Evidence on Hand

- Código-fonte funcional em monólito modular com Clean Architecture (`backend/` em FastAPI e `frontend/` em Vite 6 + React 19 + TypeScript + Tailwind CSS v4).
- Especificações e documentação de arquitetura detalhadas em `specs/`, `docs/` e `AGENTS.md`.
- Suíte de testes automatizados com cobertura de regras fiscais e integridade (`tests/`).

## Product Principles

1. **Inviolabilidade da Coleta (Portaria 671):** A batida de ponto é soberana. O colaborador tem o direito inalienável de registrar seu tempo sem bloqueios de sistema.
2. **Criptografia e Rastreabilidade Total:** Toda marcação possui assinatura digital, hash encadeado e NSR inviolável. Nenhum registro pretérito é apagado ou sobrescrito.
3. **Clareza e Transparência:** Trabalhadores e gestores visualizam saldos, ocorrências e comprovantes com exatidão matemática e sem termos ambíguos.
4. **Precisão sem Fricção:** Uma interface rápida, estável, acessível e focada na eficiência operacional do dia a dia.

## Accessibility & Inclusion

- Compatibilidade com leitores de tela e contraste acessível em ambos os modos (claro e escuro).
- Teclado 100% navegável para ações prioritárias (registro de ponto e navegação entre menus).
- Termos de consentimento claros e linguagem inclusiva conforme diretrizes da LGPD.
