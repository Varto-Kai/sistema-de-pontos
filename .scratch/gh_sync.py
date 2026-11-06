import subprocess
import urllib.request
import json

REPO = "Varto-Kai/sistema-de-pontos"

def get_token():
    out = subprocess.check_output(
        ["git", "credential", "fill"],
        input=b"protocol=https\nhost=github.com\n"
    ).decode("utf-8")
    for line in out.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("Token GitHub não encontrado.")

def api_request(method, path, data=None):
    token = get_token()
    url = f"https://api.github.com/repos/{REPO}{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "Kairos-Agent"
    }
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

TASKS = [
    (
        "TASK-039: Clean Architecture - Exceções de Domínio Puras, Ports (typing.Protocol) e Repositórios SQL (DIP)",
        "Implementa ADR-003 e GLOSSARY.md: cria `backend/core/exceptions.py`, `backend/core/ports.py` e `backend/repositories/` (`identidade_repo.py`, `rep_p_repo.py`, `ptrp_repo.py`, `fiscal_repo.py`), removendo todas as dependências de `fastapi` e `database.get_connection` de dentro dos módulos de domínio (`backend/domains/`) e desacoplando `Portaria671AFD.verificar_integridade_cadeia`."
    ),
    (
        "TASK-040: Clean Architecture - Injeção de Dependência nos Controllers e Suíte de Testes Unitários em Memória",
        "Conecta o Exception Handler global em `backend/main.py`, injeta os repositórios concretos nos routers (`backend/routers/`) e cria `tests/test_ticket_10_clean_architecture_dip.py` validando a Regra da Dependência (AST/imports) e executando os Use Cases com Fakes em memória sem banco de dados nem FastAPI."
    )
]

if __name__ == "__main__":
    nums = []
    for title, body in TASKS:
        issue = api_request("POST", "/issues", {"title": title, "body": body})
        nums.append(issue["number"])
        print(f"Created #{issue['number']}: {title}")
    print("CREATED=" + ",".join(str(n) for n in nums))
