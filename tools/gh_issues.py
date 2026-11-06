#!/usr/bin/env python3
"""
tools/gh_issues.py: Utilitário Canônico de Governança GitHub (TASK-056 & Spec 010)
Repositório: Varto-Kai/sistema-de-pontos

Fornece comandos CLI estruturados para consulta, listagem, criação e encerramento
de issues no GitHub via API REST v3, autenticado nativamente pelo Git Credential Helper.
"""

import sys
import os
import argparse
import json
import subprocess
import urllib.request
import urllib.error

DEFAULT_REPO = "Varto-Kai/sistema-de-pontos"


def get_token() -> str:
    """
    Obtém o token de autenticação do GitHub:
    1. Variável de ambiente GITHUB_TOKEN (CI/CD ou override local).
    2. Git Credential Helper do sistema operacional (Windows Credential Manager / OSX Keychain / etc.).
    """
    token = os.environ.get("GITHUB_TOKEN")
    if token and token.strip():
        return token.strip()

    try:
        proc = subprocess.run(
            ["git", "credential", "fill"],
            input=b"protocol=https\nhost=github.com\n",
            capture_output=True,
            check=True,
        )
        output = proc.stdout.decode("utf-8", errors="replace")
        for line in output.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1].strip()
    except Exception as e:
        raise RuntimeError(
            f"Falha ao obter credenciais do GitHub via git credential helper: {e}. "
            "Defina GITHUB_TOKEN no ambiente ou autentique seu cliente git."
        )

    raise RuntimeError(
        "Nenhuma credencial do GitHub encontrada. Defina GITHUB_TOKEN ou configure o git credential helper."
    )


def api_request(method: str, path: str, data: dict | None = None, repo: str = DEFAULT_REPO) -> dict | list:
    """
    Executa uma requisição HTTP autenticada à API REST do GitHub.
    """
    token = get_token()
    url = f"https://api.github.com/repos/{repo}{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "Kairos-Governance-Tool",
    }
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Erro na API do GitHub (HTTP {e.code}): {err_msg}")
    except Exception as e:
        raise RuntimeError(f"Falha de conexão com a API do GitHub: {e}")


def cmd_status(args: argparse.Namespace) -> int:
    """Exibe o estado e detalhes de uma issue específica."""
    issue = api_request("GET", f"/issues/{args.issue_number}", repo=args.repo)
    if args.json:
        print(json.dumps(issue, indent=2, ensure_ascii=False))
        return 0

    state_badge = "[OPEN]" if issue.get("state") == "open" else "[CLOSED]"
    labels = ", ".join([l.get("name", "") for l in issue.get("labels", [])])
    print(f"Issue #{issue.get('number')}: {issue.get('title')} {state_badge}")
    print(f"Autor: {issue.get('user', {}).get('login', 'desconhecido')}")
    if labels:
        print(f"Labels: {labels}")
    print(f"URL: {issue.get('html_url')}")
    print("---")
    body = (issue.get("body") or "").strip()
    print(body if body else "(sem descrição)")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """Lista as issues do repositório."""
    state = args.state
    limit = args.limit
    issues = api_request("GET", f"/issues?state={state}&per_page={limit}", repo=args.repo)

    if args.json:
        print(json.dumps(issues, indent=2, ensure_ascii=False))
        return 0

    if not issues:
        print(f"Nenhuma issue encontrada com estado '{state}'.")
        return 0

    for i in issues:
        num = i.get("number")
        title = i.get("title")
        st = i.get("state")
        print(f"#{num}: {title} [{st}]")
    return 0


def cmd_create(args: argparse.Namespace) -> int:
    """Cria uma nova issue no repositório."""
    payload = {"title": args.title}
    if args.body:
        payload["body"] = args.body

    issue = api_request("POST", "/issues", data=payload, repo=args.repo)
    if args.json:
        print(json.dumps(issue, indent=2, ensure_ascii=False))
    else:
        print(f"Created #{issue.get('number')}: {issue.get('title')}")
        print(f"URL: {issue.get('html_url')}")
    return 0


def cmd_close(args: argparse.Namespace) -> int:
    """Encerra uma issue marcando-a como 'closed'."""
    issue = api_request("PATCH", f"/issues/{args.issue_number}", data={"state": "closed"}, repo=args.repo)
    if args.json:
        print(json.dumps(issue, indent=2, ensure_ascii=False))
    else:
        print(f"Closed #{issue.get('number')}: {issue.get('title')}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Utilitário Canônico de Governança de Issues no GitHub (Kairós Core)"
    )
    parser.add_argument(
        "--repo",
        default=DEFAULT_REPO,
        help=f"Repositório no formato 'owner/repo' (padrão: {DEFAULT_REPO})",
    )

    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # status
    p_status = subparsers.add_parser("status", help="Exibe status e detalhes de uma issue")
    p_status.add_argument("issue_number", type=int, help="Número da issue")
    p_status.add_argument("--json", action="store_true", help="Saída em formato JSON estruturado")

    # list
    p_list = subparsers.add_parser("list", help="Lista issues do repositório")
    p_list.add_argument(
        "--state",
        choices=["open", "closed", "all"],
        default="all",
        help="Filtrar por estado (padrão: all)",
    )
    p_list.add_argument("--limit", type=int, default=10, help="Quantidade máxima de itens (padrão: 10)")
    p_list.add_argument("--json", action="store_true", help="Saída em formato JSON estruturado")

    # create
    p_create = subparsers.add_parser("create", help="Cria uma nova issue")
    p_create.add_argument("--title", required=True, help="Título da issue (ex: 'TASK-0XX: Título')")
    p_create.add_argument("--body", default="", help="Corpo em Markdown da issue")
    p_create.add_argument("--json", action="store_true", help="Saída em formato JSON estruturado")

    # close
    p_close = subparsers.add_parser("close", help="Fecha uma issue")
    p_close.add_argument("issue_number", type=int, help="Número da issue a ser fechada")
    p_close.add_argument("--json", action="store_true", help="Saída em formato JSON estruturado")

    args = parser.parse_args(argv)

    try:
        if args.subcommand == "status":
            return cmd_status(args)
        elif args.subcommand == "list":
            return cmd_list(args)
        elif args.subcommand == "create":
            return cmd_create(args)
        elif args.subcommand == "close":
            return cmd_close(args)
        else:
            parser.print_help()
            return 1
    except Exception as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
