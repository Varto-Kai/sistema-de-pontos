# Plano Técnico de Implementação: Tela de Login Segura & Gestão de Sessão

> **Feature ID:** `003-tela-login-segura`  
> **Status:** Etapa 4 do Ciclo SDD (Plano Técnico)  
> **Arquitetura Base:** Monólito Modular (ADR-002) & Clean Architecture  
> **Alinhamento:** OWASP ASVS v4.0, NIST SP 800-63B

---

## 1. Visão Geral da Arquitetura de Autenticação

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuário (Browser)
    participant UI as Frontend SPA (Vanilla JS)
    participant API as FastAPI Router (/api/auth)
    participant RL as Rate Limiter (SecurityEngine)
    participant DB as SQLite / PostgreSQL

    U->>UI: Informa E-mail e Senha e clica em Entrar
    UI->>API: POST /api/auth/login {email, senha}
    API->>RL: Verificar tentativas por IP e Conta
    alt Rate Limit Excedido (>= 5 falhas consecutivas)
        RL-->>API: Bloqueado (Tempo restante: X seg)
        API-->>UI: HTTP 429 Too Many Requests (Retry-After: X)
        UI->>U: Exibe Cronômetro Regressivo e desabilita botão
    else Rate Limit Liberado
        API->>DB: Buscar usuário por e-mail
        alt Usuário não encontrado ou senha inválida
            API->>RL: Registrar falha de autenticação
            API-->>UI: HTTP 401 Unauthorized ("E-mail ou senha incorretos")
            UI->>U: Exibe mensagem genérica de erro
        else Credenciais Válidas
            API->>RL: Resetar falhas da conta/IP
            API->>API: Gerar Access Token JWT (15 min) + Refresh Token
            API-->>UI: HTTP 200 OK {access_token, usuario} + Cookie HttpOnly
            UI->>UI: Gravar token em memória e transicionar view
            alt Role == Gestor
                UI->>U: Direciona para Dashboard Gestor (3 Blocos)
            else Role == Colaborador
                UI->>U: Direciona para Bater Ponto / Espelho
            else Role == Admin
                UI->>U: Direciona para Painel Fiscal / Configurações
            end
        end
    end
```

---

## 2. Componentes e Contratos de Backend

### 2.1. Rate Limiting em `backend/security.py`
```python
class RateLimiter:
    """Controle de taxa de tentativas em memória com bloqueio por janela deslizante"""
    MAX_ATTEMPTS = 5
    BLOCK_DURATION_SECONDS = 60

    @classmethod
    def check_and_increment(cls, identifier: str) -> tuple[bool, int]:
        """Retorna (permitido: bool, segundos_restantes: int)"""
```

### 2.2. Endpoints em `backend/main.py`
- `POST /api/auth/login`:
  - Entrada: `LoginRequest(email: str, senha: str)`
  - Saída: `{"access_token": str, "token_type": "bearer", "usuario": dict}`
  - Cabeçalhos: `Set-Cookie: refresh_token=...; HttpOnly; Secure; SameSite=Strict`
  - Erros: HTTP 401 (Credenciais inválidas) e HTTP 429 (Rate limit com `Retry-After`).
- `POST /api/auth/logout`:
  - Entrada: Nenhuma (usa sessão ativa)
  - Efeito: Limpa cookies de sessão e descarta referências em memória.
- `GET /api/auth/me`:
  - Valida o token atual e retorna os dados atualizados do usuário autenticado.

---

## 3. Design e Componentes do Frontend

### 3.1. Estrutura Visual em `frontend/index.html`
- `#view-login`:
  - Card centralizado full-screen responsivo com logo do Tangerino, tipografia `Plus Jakarta Sans`.
  - Formulário com campo de E-mail (`autofocus`, `type="email"`).
  - Campo de Senha (`type="password"`) com botão de alternância de visibilidade (ícone de olho).
  - Banner de erro dinâmico `#login-error-alert` com contador regressivo em caso de rate limit.
  - Botão de submissão com spinner de carregamento (#login-btn-submit).
  - Barra de atalhos rápidos de demonstração (*Showcase Pitch*: `[Gestora Mariana]`, `[Colaborador Victor]`, `[Admin]`).
- `#app-workspace`:
  - Container da aplicação principal que permanece oculto até que uma sessão válida exista.

### 3.2. Lógica de Controle em `frontend/app.js`
- `submeterLogin(event)`: Valida campos, envia POST, trata 401 e 429 (inicia cronômetro regressivo).
- `alternarVisibilidadeSenha()`: Alterna entre `password` e `text`.
- `iniciarCronometroRateLimit(segundos)`: Desabilita o botão e faz contagem regressiva visual segundo a segundo.
- `efetuarLogout()`: Dispara endpoint de logout, limpa memória e reexibe `#view-login`.
- `preencherCredenciaisDemo(perfil)`: Preenche automaticamente os campos para agilidade em apresentações.

---

## 4. Estratégia de Testes Automatizados (TDD)

Criar `tests/test_auth_security.py` cobrindo:
1. Login com credenciais válidas retorna JWT 200 e dados de usuário.
2. Login com senha errada retorna HTTP 401 com mensagem genérica (anti-enumeração).
3. 5 tentativas consecutivas de erro acionam HTTP 429 Too Many Requests com cabeçalho `Retry-After`.
4. Comparação em tempo constante (usuário inexistente vs senha incorreta).
5. Logout limpa a sessão.
