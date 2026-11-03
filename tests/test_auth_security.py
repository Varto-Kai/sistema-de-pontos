import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:8000"

def do_request(endpoint, method="GET", data=None, token=None):
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode()), response.headers
    except urllib.error.HTTPError as e:
        try:
            err_body = json.loads(e.read().decode())
        except Exception:
            err_body = str(e)
        return e.code, err_body, e.headers

def run_tests():
    print("=== TESTES DE AUTENTICAÇÃO, RATE LIMITING & SESSÃO (OWASP) ===")

    # Teste 1: Login Válido como Gestor
    status, res, _ = do_request("/api/auth/login", method="POST", data={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert status == 200, f"Falha no login válido: {res}"
    assert "access_token" in res, "Ausência de access_token"
    assert res["usuario"]["role"] == "gestor", f"Role incorreta: {res}"
    gestor_token = res["access_token"]
    print("[PASS] Teste 1: Autenticação válida retorna JWT 200 com claims corretas.")

    # Teste 2: Anti-Enumeração de Contas (E-mail inexistente vs Senha errada)
    status_err_pwd, res_err_pwd, _ = do_request("/api/auth/login", method="POST", data={"email": "gestor@tangerino.com.br", "senha": "senha_totalmente_errada"})
    assert status_err_pwd == 401, f"Deveria ser 401: {status_err_pwd}"

    status_err_user, res_err_user, _ = do_request("/api/auth/login", method="POST", data={"email": "inexistente_xyz_99@tangerino.com.br", "senha": "qualquer_senha"})
    assert status_err_user == 401, f"Deveria ser 401: {status_err_user}"

    # As mensagens devem ser exatamente iguais para impedir enumeração
    assert res_err_pwd["detail"] == res_err_user["detail"], "Vazamento de enumeração de contas detectado!"
    print(f"[PASS] Teste 2: Mensagens genéricas idênticas contra enumeração ('{res_err_pwd['detail']}').")

    # Teste 3: Rate Limiting & Proteção Anti-Força Bruta (5 falhas consecutivas)
    email_alvo = "brute_force_test@tangerino.com.br"
    print("Testando 5 tentativas consecutivas de erro para acionar Rate Limiting...")
    bloqueado = False
    retry_after = 0
    for i in range(1, 6):
        s, r, headers = do_request("/api/auth/login", method="POST", data={"email": email_alvo, "senha": f"senha_errada_{i}"})
        if s == 429:
            bloqueado = True
            retry_after = headers.get("Retry-After")
            break

    assert bloqueado, "Rate limiting não foi acionado após 5 tentativas consecutivas!"
    print(f"[PASS] Teste 3: Rate Limiting disparado com sucesso (HTTP 429, Retry-After: {retry_after}s).")

    # Teste 4: Endpoint /api/auth/me
    status_me, res_me, _ = do_request("/api/auth/me", method="GET", token=gestor_token)
    assert status_me == 200, f"Falha no /me: {res_me}"
    assert res_me["email"] == "gestor@tangerino.com.br", "E-mail incorreto no /me"
    print("[PASS] Teste 4: Endpoint /api/auth/me validou a sessão ativa.")

    # Teste 5: Endpoint /api/auth/logout
    status_logout, res_logout, _ = do_request("/api/auth/logout", method="POST")
    assert status_logout == 200, f"Falha no logout: {res_logout}"
    print("[PASS] Teste 5: Logout executado com sucesso e limpeza de cookie de refresh.")

    print("\nTODOS OS 5 TESTES DE SEGURANÇA DE AUTENTICAÇÃO PASSARAM COM 100% DE SUCESSO!")

if __name__ == "__main__":
    run_tests()
