# Arquitetura do Módulo GED & Assinaturas Eletrônicas (Kairós)

* **Autor:** Victor Lacerda
* **Data:** 2026-11-16
* **Status:** Aprovado via Grilling & Pronto para Execução / RFC

---

## 1. Visão Geral Executiva

O novo módulo **GED (Gestão Eletrônica de Documentos)** do sistema Kairós consolida a custódia digital de arquivos, a automação de documentos formais de Recursos Humanos e a infraestrutura completa de **Assinatura Eletrônica Probatória** (conforme MP 2.200-2/2001 e Lei 14.063/2020), aderente à **LGPD (Lei 13.709/2018)**.

A navegação é dividida em quatro submódulos estruturados:
1. **Documentos (`/ged/documentos`)**: Repositório central de prontuários com busca, visualização em tela, filtro de sigilo e downloads auditados.
2. **Assinaturas (`/ged/assinaturas`)**: Gestão completa de envelopes de assinatura, status em tempo real, lembretes manuais/automáticos e trilha de auditoria.
3. **Criador de documentos (`/ged/criador`)**: Criação e disparo de documentos a partir de templates parametrizados do sistema ou upload de PDFs avulsos.
4. **Configurações (`/ged/configuracoes`)**: Governança documental, matriz RBAC de sigilo de dados (geral, disciplinar, médico sensível), prazos de retenção e expurgo.

---

## 2. Decisões Arquiteturais Consolidadas (Árvore de Decisão)

| Dimensão | Decisão Aprovada | Justificativa / Impacto |
| :--- | :--- | :--- |
| **Padrão de Assinatura** | Aceite puramente declaratório com validação em dois fatores (Token JWT + OTP de 6 dígitos enviado por e-mail) e confirmação de CPF. | Validade jurídica incontestável sem atrito ou complexidade desnecessária de desenho em canvas. |
| **Rota de Assinatura** | Rota pública segura `/assinar/:token_jwt` e rota integrada ao portal do colaborador. | Atende colaboradores ativos, novos admitidos antes de onboarding completo e funcionários desligados (termos rescisórios). |
| **Segurança do OTP** | Expiração em 15 min, máximo de 3 tentativas por código, rate-limit de 60s entre reenvios. | Previne ataques de força bruta e protege a infraestrutura de e-mail contra spam. |
| **Ciclo de Vida do Envelope** | Event Sourcing com Stream dedicada `ged_envelope-{id}` e read-model relacional. | Garante integridade transacional absoluta, imutabilidade probatória e capacidade de time-travel audit. |
| **Multi-Signatários & Papéis** | Suporte a papéis (`EMITENTE`, `ASSINANTE_PRINCIPAL`, `TESTEMUNHA`) com recusa formal e justificativa obrigatória. | Respaldo probatório pleno em advertências e suspensões com acionamento de testemunhas presenciais. |
| **Motor de PDF & Manifesto** | Anexação automática de folha de encerramento com carimbo probatório, metadados forenses e QR Code de validação. | O documento mantém validade jurídica autônoma quando baixado ou impresso. |
| **Portal de Validação Pública** | Rota web `/validar-documento` para consulta por código único ou upload de PDF com conferência de hash SHA-256. | Permite a juízes, sindicatos e colaboradores atestar a veracidade do arquivo a qualquer momento. |
| **Criptografia em Repouso** | Criptografia AES-256 (`AES-GCM`) em repouso para documentos marcados como sensíveis (médicos/disciplinares). | Conformidade estrita com o Art. 11 da LGPD e isolamento contra vazamento físico de storage. |
| **Notificações & Auditoria** | Porta desacoplada `NotificationService` (E-mail SMTP padrão; extensível para WhatsApp/SMS) com log de despacho. | Armazena Message-ID, timestamp e status de envio para fins de prova pericial de convocação. |
| **Compatibilidade de Rotas** | Redirecionamento da rota legada `/gestao/documentos` para `/ged/documentos`. | Zero quebra de bookmarks ou integrações existentes. |

---

## 3. Arquitetura de Software & Modelo de Dados

### 3.1. Máquina de Estados do Envelope de Assinatura (Event Sourcing)

```mermaid
stateDiagram-v2
    [*] --> CRIADO: EnvelopeCriadoEvent
    CRIADO --> NOTIFICADO: SignatarioNotificadoEvent
    NOTIFICADO --> OTP_EMITIDO: TokenOtpEmitidoEvent
    
    OTP_EMITIDO --> ASSINADO: AssinaturaConfirmadaEvent (CPF + OTP)
    OTP_EMITIDO --> RECUSADO: AssinaturaRecusadaEvent (com Justificativa)
    
    ASSINADO --> NOTIFICADO: Próximo Signatário (se multi-signatário)
    ASSINADO --> CONCLUIDO: Todos Assinaram -> ManifestoGeradoEvent
    
    NOTIFICADO --> EXPIRADO: PrazoExpiradoEvent
    CRIADO --> CANCELADO: EnvelopeCanceladoEvent
    NOTIFICADO --> CANCELADO: EnvelopeCanceladoEvent
    
    RECUSADO --> TESTEMUNHAS_ACIONADAS: TestemunhasConvocadasEvent
```

### 3.2. Estrutura de Tabelas & Projeções (PostgreSQL / SQLite)

1. **`ged_templates`**: Modelos pré-configurados (`ADVERTENCIA`, `SUSPENSAO`, `BANCO_HORAS`, `EPI`, `ATA_REUNIAO`) com corpo HTML/Handlebars e lista de variáveis esperadas.
2. **`ged_envelopes_read_model`**: Projeção de leitura dos envelopes com status (`PENDENTE`, `EM_ANDAMENTO`, `CONCLUIDO`, `RECUSADO`, `EXPIRADO`), data limite, arquivo original e arquivo assinado.
3. **`ged_signatarios_read_model`**: Lista de participantes por envelope, ordem de assinatura, papel, e-mail, CPF, status, tentativas de OTP e dados da confirmação.
4. **`ged_auditoria_envio`**: Log de entregas de notificações (Message-ID, canal, destinatário, resposta do gateway).
5. **`ged_configuracoes_pastas`**: Categorias de documentos, nível de sigilo (`PUBLICO`, `RESTRITO_GESTOR`, `CONFIDENCIAL_RH`, `MEDICO_SENSIVEL`), tempo de retenção em anos e flags de criptografia.

---

## 4. Próximos Passos & Entregáveis

- [ ] **Fase 1 (Backend Core & Modelos)**:
  - Criação da tabela `ged_templates`, `ged_envelopes_read_model` e `ged_signatarios_read_model`.
  - Implementação dos Domain Events no `EventStore` (`EnvelopeCriado`, `TokenOtpEmitido`, `AssinaturaConfirmada`, `AssinaturaRecusada`, `ManifestoGerado`).
  - Serviço de renderização e anexação do Manifesto de Auditoria em PDF (`reportlab` / `pypdf`) com geração de QR Code.
- [ ] **Fase 2 (Serviços de Assinatura & Segurança)**:
  - Gerador/Validador de OTP de 6 dígitos com expiração de 15 min e rate limiting.
  - Criptografia AES-256 no armazenamento de documentos sensíveis.
  - Endpoints REST para `/api/ged/envelopes`, `/api/ged/assinar/publico` e `/api/ged/validar`.
- [ ] **Fase 3 (Frontend & Design System Kairós)**:
  - Reestruturação do menu lateral: Pasta expansível `GED` com os 4 itens (`Documentos`, `Assinaturas`, `Criador de documentos`, `Configurações`).
  - Tela pública `/assinar/:token` minimalista e responsiva para smartphone.
  - Painel de gestão de envelopes com filtros de status e botões de ação (Reenviar lembrete, Ver histórico de auditoria, Baixar certificado).
  - Tela pública `/validar-documento` com leitor de QR Code ou busca por código verificador.
