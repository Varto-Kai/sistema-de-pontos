# Plano Técnico: Feature 007 - Branding Kairós, Menu Dinâmico por Role & Conformidade Sólides

> **Feature ID:** `007-branding-kairos-menu-rbac`  
> **Status:** ETAPA 4 DO CICLO SDD (PLANO TÉCNICO)  
> **Portão de Qualidade 1:** APROVADO NA CLARIFICAÇÃO  

---

## 1. Arquitetura da Solução

### 1.1 Remoção do Seletor de Demonstração
- Exclusão do elemento `#sel-role-demo` da header em `frontend/index.html`.
- Remoção da função `trocarPerfilDemonstracao` de `frontend/app.js`.

### 1.2 Segregação Dinâmica do Menu Lateral
- Implementação de visibilidade condicional na função `atualizarInterfaceUsuario()`:
  - **Colaborador:** Apenas `#nav-dashboard`, `#nav-registro` e `#nav-folha-ponto`.
  - **Gestor/Admin:** Menu completo incluindo `#nav-tratamento`, `#nav-fechamento` e `#nav-ajustes`.
- Proteção de navegação em `trocarAba(abaId)`.

### 1.3 Branding Kairós
- Atualização visual e institucional do nome do software para **Kairós** no frontend e backend.

---

## 2. Testes e Validação
- Execução de todas as suítes de testes automatizados (`tests/`).
- Validação manual das interfaces nos perfis Colaborador, Gestor e Admin.
