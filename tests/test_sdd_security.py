import urllib.request
import json
import sys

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
            return response.status, json.loads(response.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err_body = json.loads(e.read().decode())
        except Exception:
            err_body = str(e)
        return e.code, err_body

def run_tests():
    print("=== INICIANDO SUÍTE DE TESTES SDD: SEGURANÇA, LGPD & RBAC ===")

    # 1. Login como Admin
    status, res = do_request("/api/auth/login", method="POST", data={"email": "admin@tangerino.com.br", "senha": "admin123"})
    assert status == 200, f"Falha login admin: {res}"
    admin_token = res["access_token"]
    print("[PASS] Teste 1: Autenticação JWT Admin realizada com sucesso.")

    # 2. Login como Gestor (Mariana)
    status, res = do_request("/api/auth/login", method="POST", data={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert status == 200, f"Falha login gestor: {res}"
    gestor_token = res["access_token"]
    print("[PASS] Teste 2: Autenticação JWT Gestor realizada com sucesso.")

    # 3. Login como Colaborador (Victor)
    status, res = do_request("/api/auth/login", method="POST", data={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert status == 200, f"Falha login colab: {res}"
    colab_token = res["access_token"]
    print("[PASS] Teste 3: Autenticação JWT Colaborador realizada com sucesso.")

    # 4. RBAC: Gestor tentando baixar AFD oficial do MTE (deve retornar 403 Forbidden)
    status, res = do_request("/api/export/afd", method="GET", token=gestor_token)
    assert status == 403, f"Gestor não deveria poder exportar AFD! Status: {status}"
    print(f"[PASS] Teste 4: RBAC bloqueou Gestor ao exportar AFD (HTTP {status}).")

    # 5. RBAC: Colaborador tentando registrar ponto para outro funcionário (ID 2)
    status, res = do_request("/api/ponto/registrar", method="POST", data={"colaborador_id": 2, "senha": "colab123", "tipo_coletor": "02"}, token=colab_token)
    assert status == 403, f"Colaborador não deveria poder registrar ponto de outrem! Status: {status}"
    print(f"[PASS] Teste 5: RBAC bloqueou Colaborador tentando bater ponto de colega (HTTP {status}).")

    # 6. Governança EC-002: Gestor tentando auto-aprovar ajuste próprio (ID 2)
    status, res = do_request("/api/ajustes", method="POST", data={
        "colaborador_id": 2,
        "data_ajuste": "2026-11-03",
        "hora_ajuste": "14:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "Tentativa de auto-aprovação"
    }, token=gestor_token)
    assert status == 403, f"Auto-aprovação de gestor deveria ser bloqueada! Status: {status}"
    print(f"[PASS] Teste 6: Bloqueio estrito de auto-aprovação de gestor confirmado (HTTP {status}).")

    # 7. LGPD: Gestor listando ajustes -> CID de atestado deve vir com sigilo médico
    status, ajustes = do_request("/api/ajustes", method="GET", token=gestor_token)
    assert status == 200
    for aj in ajustes:
        if aj.get("tipo_ajuste") == "ABONO_ATESTADO" and aj["colaborador_id"] != 2:
            assert "Sigilo Médico" in aj["motivo_legal"], f"CID não mascarado para o gestor: {aj}"
    print("[PASS] Teste 7: LGPD e Sigilo Médico de CID verificados para Gestor.")

    # 8. LGPD: Termo de Consentimento para novo colaborador (Carlos)
    status, res = do_request("/api/auth/login", method="POST", data={"email": "carlos@tangerino.com.br", "senha": "carlos123"})
    assert status == 200
    carlos_token = res["access_token"]

    status, res = do_request("/api/lgpd/consentimento", method="POST", data={"versao_termo": "1.0-2026"}, token=carlos_token)
    assert status == 200 and res["sucesso"] is True
    print("[PASS] Teste 8: Termo de Consentimento LGPD auditado e registrado com sucesso.")

    print("\nTODOS OS 8 TESTES DO CICLO SDD PASSARAM COM SUCESSO ABSOLUTO!")

if __name__ == "__main__":
    run_tests()
