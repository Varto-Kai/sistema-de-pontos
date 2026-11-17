# ADR-008: Modelagem de Hierarquia Organizacional Multi-Nível (Unidade > Setor > Equipe) e Resolução de Escopo RBAC

## Contexto & Decisão

O modelo cadastral original de colaboradores utilizava uma string livre para `departamento` e um identificador recursivo simples `gestor_id`, o que restringia o escopo de liderança a um relacionamento uninível e impedia a representação fiel de operações com múltiplos turnos e departamentos.

Decidimos modelar formalmente a estrutura organizacional em três entidades relacionais normalizadas (`unidades`, `setores` e `equipes`):
- `unidades`: Representam filiais físicas ou polos operacionais vinculados à empresa.
- `setores`: Departamentos formais vinculados a uma unidade, possuindo um `gerente_colaborador_id`.
- `equipes`: Células operacionais de trabalho vinculadas a um setor, possuindo um `supervisor_colaborador_id`.

A resolução de escopo de acesso (`listar_liderados_gestor_sql`) passa a operar dinamicamente por governança hierárquica:
- Usuários `admin` e `rh` possuem visão global irrestrita de todas as unidades, setores e equipes.
- Usuários com papel `gestor` designados como **Gerente de Setor** têm escopo expandido para todos os colaboradores de todas as equipes daquele setor.
- Usuários com papel `gestor` designados como **Supervisor de Equipe** têm escopo restrito exclusivamente aos colaboradores da sua equipe direta.

Essa arquitetura elimina a necessidade de papéis customizados e frágeis no token JWT, delegando a segregação de dados a uma resolução SQL canônica e auditável.

## Opções Consideradas

1. **Auto-relacionamento recursivo livre (`parent_gestor_id` indefinido):** Rejeitado devido à complexidade de consultas com CTEs recursivas e vulnerabilidade a ciclos infinitos na árvore de liderança.
2. **String simples de departamento + papéis estáticos no JWT (`gerente_setor`, `supervisor`):** Rejeitado por acoplar permissões a nomes voláteis de departamento e exigir invalidação de tokens a cada remanejamento interno.
3. **Estrutura canônica em 3 níveis (`Unidade > Setor > Equipe`) com gerência explícita:** Escolhido por balancear profundidade ideal para operações de RH/Call-Center com indexação eficiente e determinação de escopo direta.
