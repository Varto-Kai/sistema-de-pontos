# Checklist de Requisitos: Tela de Login Segura e RBAC

> **Feature ID:** `003-tela-login-segura`  
> **Status:** Etapa 2 (Especificação) -> Etapa 3 (Clarificação)

---

## 1. Verificação de Completude dos Requisitos Funcionais

- [x] `RF-001`: Tela de login responsiva e proporcional à tela com visual clean e profissional.
- [x] `RF-002`: Autenticação via PBKDF2-HMAC-SHA256 com salt único.
- [x] `RF-003`: Mensagens genéricas contra enumeração de contas.
- [x] `RF-004`: Proteção contra timing attacks em e-mails não existentes.
- [x] `RF-005`: Rate limiting com bloqueio temporário após 5 tentativas consecutivas.
- [x] `RF-006`: Segregação entre Access Token em memória e Refresh Token em cookie HttpOnly.
- [x] `RF-007`: Redirecionamento dinâmico baseado em papel RBAC (Gestor, Colaborador, Admin).
- [x] `RF-008`: Alternador de visibilidade de senha (ícone de olho).
- [x] `RF-009`: Endpoint e fluxo de logout seguro com limpeza de sessão.
- [x] `RF-010`: Trilha de auditoria estruturada com logs de autenticação.

---

## 2. Casos de Borda e Testes Críticos

- [x] `EC-001`: Teste de rate limiting após 5 falhas consecutivas (HTTP 429).
- [x] `EC-002`: Rejeição de formatos de e-mail inválidos e tentativas de SQL Injection.
- [x] `EC-003`: Tratamento elegante de sessão expirada.
- [x] `EC-004`: Interceptação obrigatória para termo LGPD pendente.
