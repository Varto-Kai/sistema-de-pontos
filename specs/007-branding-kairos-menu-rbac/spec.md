# Especificação Funcional: Branding Kairós, Menu Dinâmico por Role e Conformidade REP-P (Guia Sólides)

> **Feature ID:** `007-branding-kairos-menu-rbac`  
> **Status:** ESPECIFICAÇÃO & CLARIFICAÇÃO (Etapas 2 e 3 do Ciclo SDD)  
> **Prioridade:** P1 (Alta / UX, Governança RBAC e Identidade Visual)  
> **Fundamentação Regulatória:** Portaria MTP nº 671/2021 (REP-P e Art. 84 - Espelho de Ponto), CLT Art. 74 e Melhores Práticas de Ponto Digital (Guia Sólides).

---

## 1. Visão Geral & Objetivos

Esta especificação implementa três diretrizes essenciais de usabilidade, governança de acesso e posicionamento do produto:

1. **Remoção Definitiva do Seletor de Perfis de Demonstração na Header (`RF-001`):**
   - Eliminar a `div` com o elemento `#sel-role-demo` e o ícone `fa-user-gear` do topo da aplicação.
   - O fluxo de autenticação e alternância de contas passa a ser 100% governado pela Tela de Login Segura (`#tela-login`) e encerramento explícito de sessão via Logout Seguro (`efetuarLogout()`), impedindo trocas de contexto sem validação de credenciais.

2. **Segregação Estrita do Menu de Navegação por Perfil de Acesso (`RF-002`):**
   - **Colaborador Comum (ex: Victor Lacerda / Carlos Rocha):**  
     O menu lateral exibe estritamente:
     - **Dashboard:** Visão pessoal com marcações do dia e saldo individual.
     - **Bater Ponto:** Interface minimalista e segura de registro com confirmação de senha.
     - **Folha de Ponto:** Acesso exclusivo ao seu próprio espelho mensal para conferência diária, ocorrências e assinatura digital eletrônica (Art. 84 da Portaria 671), sem acesso ao seletor de outros colaboradores.
     - *Ocultos para Colaborador:* Tratamento (PTRP), Ajustes & Atestados e configurações corporativas.
   - **Gestor (ex: Mariana Costa):**  
     Mantém a estrutura executiva completa de liderança:
     - Dashboard (Visão do Líder com Pendências, Banco de Horas e Escala).
     - Bater Ponto (Registro pessoal do próprio gestor).
     - Tratamento (PTRP).
     - Espelho & Folha da Equipe.
     - Ajustes & Atestados.
   - **Administrador (RH / DP):**  
     Acesso integral a todas as abas, incluindo auditoria fiscal do AFD Portaria 671.

3. **Mudança de Marca Oficial para Kairós (`RF-003`):**
   - Atualizar a identidade visual e textual da aplicação para **Kairós** (título da página `<title>`, logo da barra lateral, cabeçalhos do sistema e textos institucionais de conformidade REP-P).
   - Manter os e-mails e credenciais cadastrais existentes para continuidade operacional.

4. **Alinhamento com Diretrizes do Guia Sólides de Ponto Eletrônico (`RF-004`):**
   - Incorporar a visão de transparência para o empregado (acompanhamento contínuo da folha de ponto sem depender do fechamento mensal para detectar divergências).
   - Segregação clara entre a função de registro (inviolável) e a função de tratamento de ponto (restrita aos líderes e RH).

---

## 2. Requisitos Funcionais Numerados

- **`RF-001` (Eliminação do Demo Switcher no Topo):** A div contendo `#sel-role-demo` deve ser completamente removida do HTML e suas chamadas órfãs saneadas do JavaScript.
- **`RF-002` (Menu Lateral Dinâmico por Role):**
   - Renderizar no menu do Colaborador apenas: `nav-dashboard`, `nav-registro` e `nav-folha-ponto` (redirecionando para a visão do espelho pessoal).
   - Renderizar no menu do Gestor: `nav-dashboard`, `nav-registro`, `nav-tratamento`, `nav-fechamento` e `nav-ajustes`.
   - Garantir que se um colaborador tentar acessar URLs ou abas gerenciais, a interface redirecione para o dashboard pessoal.
- **`RF-003` (Identidade Visual Kairós):**
   - Modificar `<title>` para `Kairós - Sistema de Ponto Eletrônico Digital (REP-P)`.
   - Atualizar o logotipo na barra lateral para exibir a marca **Kairós** com subtítulo *"Gestão Inteligente de Jornada"*.
- **`RF-004` (Aba Folha de Ponto do Colaborador):**
   - Quando logado como Colaborador, a aba de espelho exibe o título *"Folha de Ponto Individual"*, bloqueando a troca de colaborador e ocultando cards de auditoria de terceiros e arquivos fiscais corporativos (AFD restrito ao Admin).

---

## 3. Casos de Borda e Erros (`EC-xxx`)

- **`EC-001` (Colaborador tentando alternar aba de Tratamento via console/atalho):** A função `trocarAba` valida a role do usuário; caso role seja `colaborador` e tente aba não autorizada, redireciona para `dashboard`.
- **`EC-002` (Usuário recém-deslogado):** A interface limpa qualquer vestígio de menu gerencial e restaura o estado padrão após logout.
