# Constituição do Sistema de Ponto Eletrônico (Tangerino Core)
<!-- Diretriz Canônica de Governança do Ciclo SDD -->

## 1. Princípios Invioláveis de Arquitetura & Governança

### I. Primazia da Especificação e Rigor do Ciclo SDD
Nenhum código de produção ou teste é gerado sem que a respectiva especificação tenha passado pelos dois Portões de Qualidade (Portão 1: Clarificação; Portão 2: Análise Cruzada). A especificação (`spec.md`) e o plano (`plan.md`) são os artefatos de verdade.

### II. Conformidade Regulatória Rigorosa (Portaria MTP nº 671/2021)
1. **Imutabilidade e Não-Repúdio:** Marcações brutas não sofrem `UPDATE` ou `DELETE`. Correções são registradas exclusivamente na tabela de `ajustes`.
2. **Encadeamento Criptográfico SHA-256:** Registro Tipo 7 deve sempre calcular o hash com encadeamento estrito do hash anterior.
3. **Auditoria Total:** Toda ação administrativa (gestor/RH/admin) deve ter autor, timestamp, motivo legal (Art. 473 CLT) e trilha de auditoria indelével.

### III. Proteção de Dados e Privacidade (LGPD - Lei nº 13.709/2018)
1. **Minimização de Dados Sensíveis:** Fotos e dados biométricos faciais devem ter tratamento segregado, com retenção restrita ao propósito de autenticação de ponto.
2. **Mascaramento e Anonimização:** Exibição pública e em relatórios operacionais com dados mascarados (ex: CPF `***.456.789-**`).
3. **Direito do Titular:** O colaborador deve ter visibilidade completa sobre o tratamento de seus dados, comprovantes emitidos e registros biométricos.

### IV. Segregação de Funções e Controle de Acesso (RBAC)
O sistema deve implementar estrita separação entre perfis:
- **Colaborador (Usuário Comum):** Bater ponto próprio, visualizar comprovantes pessoais, assinar espelho de ponto próprio e solicitar ajustes com justificativa.
- **Gestor:** Visualizar equipe sob sua supervisão, auditar inconsistências (batidas ímpares, atrasos), aprovar/rejeitar solicitações de ajustes e lançar atestados médicos.
- **Administrador (RH / DP):** Gestão corporativa, parametrização de escalas e geofencing, exportação de arquivos fiscais (AFD/AEJ), integração com folha e auditoria de segurança.

### V. Design de Testes e Seams Desacoplados (Matt Pocock Pattern)
Regras de cálculo, autorização de papéis e integridade criptográfica devem ser testáveis em seus *highest seams*, isoladas de efeitos colaterais de rede ou banco de dados.
