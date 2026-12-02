# Especificação: CLI Única de Governança GitHub & Tool Economy

## Metadados
- **ID da Feature:** `010-cli-governanca-github-tool-economy`
- **Issue GitHub:** [#56](https://github.com/Varto-Kai/sistema-de-pontos/issues/56)
- **Status:** Aprovado
- **Diretrizes Vinculadas:** [`AGENTS.md`](../../AGENTS.md) §3 (Governança Git & GitHub Issues) e Artigo II da Constituição (CLI Interface Mandate)
- **Data:** 2026-11-06

---

## 1. Contexto e Problema de Engenharia

Durante os ciclos de remediação rápida, foram criados múltiplos scripts pontuais em `.scratch/` (`gh_sync.py`, `manage_issues.py`) para interagir com a API do GitHub diante da ausência do utilitário `gh` no PATH do ambiente Windows.
Essa proliferação de scripts dispersos gerou:
1. Inconsistência de interface (parâmetros divergentes, funções com nomes diferentes).
2. Poluição do diretório `.scratch/`, que é reservado para notas de trabalho temporárias e não código de governança.
3. Risco de falhas em automações futuras devido à falta de contrato e testes formais.

A presente especificação formaliza a consolidação dessas ferramentas em uma CLI única, tipada, testada e documentada: `tools/gh_issues.py`.

---

## 2. Requisitos Funcionais (RF)

- **RF-001 (CLI Canônica de Governança):** Criar o utilitário `tools/gh_issues.py` baseado na biblioteca padrão do Python (`argparse`, `urllib.request`, `json`, `subprocess`), sem novas dependências externas.
- **RF-002 (Subcomandos Obrigatórios):**
  - `status <issue_number>`: Retorna os metadados da issue (número, título, estado [open/closed], autor, labels e corpo). Suporta flag opcional `--json` para emissão estruturada (Constituição Art. II).
  - `list [--state all|open|closed] [--limit N]`: Lista as issues do repositório em formato tabular ou JSON.
  - `create --title <titulo> [--body <corpo>]`: Cria uma nova issue no repositório GitHub `Varto-Kai/sistema-de-pontos` e exibe o número atribuído.
  - `close <issue_number>`: Fecha a issue especificada marcando seu estado como `closed`.
- **RF-003 (Autenticação Automática via Git Credential Helper):** Obter o token de autenticação via `git credential fill` de forma não-interativa e segura, integrando-se nativamente com as credenciais salvas do Git.
- **RF-004 (Limpeza de `.scratch/`):** Remover do versionamento os scripts descartados `.scratch/gh_sync.py` e `.scratch/manage_issues.py`.
- **RF-005 (Documentação Canônica):** Atualizar `docs/agents/issue-tracker.md` para orientar agentes e desenvolvedores sobre a utilização de `python tools/gh_issues.py` em todas as fases do workflow.
- **RF-006 (Testes Unitários & Tratamento de Erro):** Construir testes automatizados em `tests/test_ticket_14_tools_gh_issues.py` validando o parser, subcomandos e cenários de falha de conexão/token ausente.

---

## 3. Critérios de Aceitação (DoD)

1. [x] Comando `python tools/gh_issues.py status 52` executa e retorna o status `closed`.
2. [x] Zero scripts Python em `.scratch/`.
3. [x] `docs/agents/issue-tracker.md` referencia formalmente `tools/gh_issues.py`.
4. [x] Testes em `tests/test_ticket_14_tools_gh_issues.py` passam com 100% de sucesso.
5. [x] 100% da suíte de testes do projeto (`pytest`) passa.
6. [x] Banco de dados limpo via `python reset_ambiente.py`.
