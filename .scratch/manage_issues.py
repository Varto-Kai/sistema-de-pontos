import subprocess
import urllib.request
import json
import sys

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

if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "list"
    if action == "list":
        issues = api_request("GET", "/issues?state=all&per_page=10")
        for i in issues:
            print(f"#{i['number']}: {i['title']} [{i['state']}]")
    elif action == "close":
        num = sys.argv[2]
        res = api_request("PATCH", f"/issues/{num}", {"state": "closed"})
        print(f"Closed #{num}")
    elif action == "create":
        title = sys.argv[2]
        body = sys.argv[3] if len(sys.argv) > 3 else ""
        res = api_request("POST", "/issues", {"title": title, "body": body})
        print(f"Created #{res['number']}: {res['title']}")
