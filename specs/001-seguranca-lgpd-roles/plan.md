# Plano Técnico (SDD): Segurança, LGPD e Controle de Acesso por Papéis (RBAC)

**Feature Branch**: `001-seguranca-lgpd-roles`  
**Referência de Especificação**: `specs/001-seguranca-lgpd-roles/spec.md`  
**Status**: Proposto / Em Elaboração  
**Portão de Qualidade 1 (Clarificação)**: APROVADO em 2026-11-03  

---

## 1. Arquitetura de Módulos e Stack Tecnológica

O sistema estende a arquitetura modular com a introdução do subsistema de segurança e privacidade:

```
[ Camada de Entrada REST ]
    ├── /api/auth/login, /api/auth/refresh, /api/auth/me (JWT Auth)
    ├── Dependência de Segurança: get_current_user, require_role(["admin", "gestor", ...])
    └── Filtros LGPD: Payload Sanitizer (mascaramento de CPF e sigilo de CID)
         │
         ▼
[ Camada de Negócio e Seams de Segurança ]
    ├── SecurityEngine: Hashing bcrypt/PBKDF2 de senhas, geração e decodificação JWT
    ├── RoleAuthorizer: Verificação de escopo de liderança (gestor vs liderados) e auto-aprovação
    ├── PrivacyEngine: Criptografia simétrica AES-GCM para dados biométricos e termos LGPD
    └── Portaria671AFD + CalculationEngine (Intactos e determinísticos)
         │
         ▼
[ Camada de Persistência (SQLite) ]
    ├── Tabela `usuarios` (id, email, senha_hash, role, colaborador_id, ativo)
    ├── Tabela `termos_consentimento_lgpd` (id, usuario_id, versao, ip, aceito_em)
    └── Alterações em `colaboradores` (adicionando `gestor_id`) e `ajustes` (validação de auto-aprovação)
```

---

## 2. Decisões Técnicas com Justificativa (DT-XXX)

### DT-01: Autenticação JWT com Refresh Token HttpOnly
- **Decisão:** Access token JWT com expiração curta (15 minutos) assinado com HMAC-SHA256 (`HS256`) + Refresh token opaco com expiração de 7 dias armazenado em Cookie seguro `HttpOnly`, `SameSite=Strict`.
- **Justificativa:** Proteção contra ataques XSS (Cross-Site Scripting) no armazenamento de tokens e redução de superfície de ataque caso um access token seja interceptado em trânsito.

### DT-02: Segregação Hierárquica Estrita de Gestores e Bloqueio de Auto-Aprovação
- **Decisão:** A tabela `colaboradores` recebe a coluna `gestor_id REFERENCES colaboradores(id)`. No endpoint `POST /api/ajustes/{id}/aprovar` ou `POST /api/ajustes`:
  - Se `usuario.role == 'gestor'`, o sistema verifica se `colaborador_alvo.gestor_id == usuario.colaborador_id`.
  - Se `ajuste.colaborador_id == usuario.colaborador_id`, o sistema **bloqueia com HTTP 403 Forbidden** (Auto-aprovação proibida; deve ser encaminhada a Admin/RH).
- **Justificativa:** Prevenção de conflito de interesses e conformidade com controles internos de auditoria contábil/trabalhista.

### DT-03: Proteção de Dados Sensíveis e Sigilo Médico (LGPD)
- **Decisão:** 
  1. Criação do endpoint `POST /api/lgpd/consentimento` para gravação do aceite do colaborador com hash do termo e carimbo temporal.
  2. Em requisições de listagem de ajustes e espelhos por usuários com papel `gestor`, o campo `motivo_legal` e `anexo_nome` são mascarados para `"Sigilo Médico / Atestado Homologado"`, impedindo a exposição indevida do diagnóstico CID a superiores hierárquicos não médicos.
  3. No cadastro e resposta geral da API, o CPF do colaborador é retornado com máscara (`***.456.789-**`) exceto para emissão restrita de arquivos fiscais do Ministério do Trabalho pelo Administrador.
- **Justificativa:** Cumprimento do Art. 11 da LGPD (tratamento de dados sensíveis de saúde e biometria) e resoluções do Conselho Federal de Medicina (CFM) sobre sigilo de atestados.

### DT-04: Servidor Autoritativo e Detecção de Clock Drift
- **Decisão:** O endpoint `/api/ponto/registrar` sempre grava `data_hora_marcacao` e `data_hora_gravacao` utilizando o relógio oficial do servidor NTP (`datetime.now()`) no fuso `-03:00` quando a batida é online. No modo offline, o sistema aceita a marcação na fila, calcula a diferença $\Delta t = |t_{\text{cliente}} - t_{\text{sincronizacao}}|$; se $\Delta t > 5\text{ min}$ sem lote sequencial prévio, marca a flag `alerta_auditoria = 'DESVIO_RELOGIO_DETECTADO'`.
- **Justificativa:** Atendimento ao Art. 76 da Portaria 671 que veda dispositivos que permitam adulteração do horário legal de marcação.

---

## 3. Modelo de Dados Atualizado (Schema DDL)

```sql
-- Tabela de Credenciais e Usuários do Sistema
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    colaborador_id INTEGER UNIQUE,
    email TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'gestor', 'colaborador')),
    termo_lgpd_aceito BOOLEAN DEFAULT 0,
    termo_lgpd_data TEXT,
    ativo BOOLEAN DEFAULT 1,
    criado_em TEXT NOT NULL,
    FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
);

-- Tabela de Auditoria de Termos LGPD
CREATE TABLE IF NOT EXISTS termos_consentimento_lgpd (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL,
    versao_termo TEXT NOT NULL,
    conteudo_resumo TEXT NOT NULL,
    ip_origem TEXT,
    aceito_em TEXT NOT NULL,
    FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
);

-- Adição de campos em colaboradores e ajustes
-- colaboradores: gestor_id (supervisor direto)
-- marcacoes: alerta_auditoria (para registrar clock drift ou tentativa anômala)
```

---

## 4. Constitution Check (Conferência de Conformidade)

| Requisito Constitucional | Conformidade do Plano | Evidência / Mecanismo |
| :--- | :---: | :--- |
| **I. Primazia da Especificação (SDD)** | Sim | `spec.md` clarificado e aprovado no Portão 1 orienta este plano. |
| **II. Rigor Portaria 671 (Imutabilidade & Encadeamento)** | Sim | Nenhuma tabela de marcação é deletável; hashes SHA-256 preservados. |
| **III. Tolerâncias da CLT (Art. 58/73)** | Sim | Motor `CalculationEngine` permanece desacoplado e intocado. |
| **IV. Seams Desacoplados (Matt Pocock)** | Sim | Módulos `SecurityEngine` e `RoleAuthorizer` testáveis sem I/O. |
| **V. Auditoria de Ajustes e LGPD** | Sim | Sigilo de CID para gestores, termos de consentimento e trilha de auditoria. |
