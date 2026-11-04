# Decomposição de Tarefas: Feature 007 - Branding Kairós, Menu Dinâmico por Role & Conformidade Sólides

> **Feature ID:** `007-branding-kairos-menu-rbac`  
> **Status:** ETAPA 5 DO CICLO SDD (TAREFAS + ISSUES)  
> **Governança:** Cada tarefa vira uma Issue no GitHub antes da codificação, recebe commit atômico e push.

---

## Lista de Tarefas

### `TASK-020`: Frontend - Remoção do Seletor de Demonstração e Aplicação da Marca Kairós
- **Descrição:** Remover a `div` com `#sel-role-demo` e o ícone `fa-user-gear` da header superior em `frontend/index.html`. Atualizar o `<title>`, o logotipo da barra lateral e os textos da interface para a marca **Kairós**. Atualizar título do FastAPI em `backend/main.py`.
- **Critério de Aceite:** Header superior limpo sem seletores de demonstração. Marca Kairós visível em todas as telas.
- **Arquivo Alvo:** `frontend/index.html`, `backend/main.py`

### `TASK-021`: Frontend - Segregação Dinâmica do Menu Lateral por Role
- **Descrição:** Ajustar o menu lateral em `frontend/index.html` e a lógica de renderização em `frontend/app.js`: Colaborador visualiza estritamente `nav-dashboard`, `nav-registro` e `nav-folha-ponto`. Gestor/Admin visualizam o menu completo. Ocultar blocos de setores e abas gerenciais para colaboradores.
- **Critério de Aceite:** Colaborador Victor logado tem acesso unicamente às 3 opções solicitadas. Gestora Mariana mantém as 5 opções completas.
- **Arquivo Alvo:** `frontend/index.html`, `frontend/app.js`

### `TASK-022`: Frontend - Mapeamento e Proteção de Navegação da Folha de Ponto
- **Descrição:** Implementar o manipulador de navegação para a aba "Folha de Ponto" do Colaborador, carregando seu espelho individual e bloqueando o acesso de colaboradores a rotas de tratamento/gestão de terceiros.
- **Critério de Aceite:** Ao clicar em "Folha de Ponto", o colaborador visualiza seu espelho mensal com histórico e botão de assinatura eletrônica.
- **Arquivo Alvo:** `frontend/app.js`

### `TASK-023`: Testes Automatizados, Fechamento de Issues e Sincronização GitHub
- **Descrição:** Executar toda a suíte de testes automatizados garantindo 100% de sucesso. Fechar as issues no GitHub e executar commit e push para a branch `main`.
- **Critério de Aceite:** Suíte de testes 100% verde, issues fechadas e commit sincronizado no GitHub.
- **Arquivo Alvo:** `tests/`
