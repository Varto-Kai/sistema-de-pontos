import urllib.request
import json
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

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
    print("=== TESTES DE BLOQUEIO DE ACESSO CRUZADO & CONFIRMAÇÃO DE SENHA (FEATURE 005) ===")

    # 1. Login como Colaborador 1 (Victor Lacerda: colaborador@kairos.com.br / colab123)
    s, r = do_request("/api/auth/login", method="POST", data={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert s == 200, f"Falha no login do colaborador 1: {r}"
    token_colab1 = r["access_token"]
    assert r["usuario"]["colaborador_id"] == 1

    # 2. Login como Gestora (Mariana Costa: gestor@kairos.com.br / gestor123)
    s, r = do_request("/api/auth/login", method="POST", data={"email": "gestor@kairos.com.br", "senha": "gestor123"})
    assert s == 200, f"Falha no login da gestora: {r}"
    token_gestor = r["access_token"]
    assert r["usuario"]["colaborador_id"] == 2

    # 3. Login como Admin sem colaborador vinculado (admin@kairos.com.br / admin123)
    s, r = do_request("/api/auth/login", method="POST", data={"email": "admin@kairos.com.br", "senha": "admin123"})
    assert s == 200, f"Falha no login do admin: {r}"
    token_admin = r["access_token"]
    assert r["usuario"]["colaborador_id"] is None

    # Teste 1: Tentativa de Gestor bater ponto de Liderado (Bloqueio de Acesso Cruzado) -> Deve retornar HTTP 403 Forbidden
    payload_cruzado = {
        "colaborador_id": 1, # Liderado Victor Lacerda
        "senha": "gestor123",
        "tipo_coletor": "02"
    }
    s_cruzado, r_cruzado = do_request("/api/ponto/registrar", method="POST", data=payload_cruzado, token=token_gestor)
    assert s_cruzado == 403, f"Esperado 403 para registro cruzado, recebido {s_cruzado}: {r_cruzado}"
    assert "Bloqueio de Acesso Cruzado" in r_cruzado["detail"], f"Mensagem incorreta: {r_cruzado}"
    print("[PASS] Teste 1: Bloqueio de Acesso Cruzado - Gestor impedido de registrar ponto por liderado (HTTP 403).")

    # Teste 2: Admin sem vínculo de colaborador tentando bater ponto -> Deve retornar HTTP 400 Bad Request
    s_admin, r_admin = do_request("/api/ponto/registrar", method="POST", data={"senha": "admin123"}, token=token_admin)
    assert s_admin == 400, f"Esperado 400 para admin sem vínculo, recebido {s_admin}: {r_admin}"
    assert "sem perfil de colaborador" in r_admin["detail"]
    print("[PASS] Teste 2: Usuário sem vínculo de colaborador impedido de bater ponto (HTTP 400).")

    # Teste 3: Colaborador 1 tenta bater ponto com senha incorreta -> Deve retornar HTTP 401 Unauthorized
    payload_senha_errada = {
        "colaborador_id": 1,
        "senha": "senha_totalmente_errada",
        "tipo_coletor": "02"
    }
    s_err, r_err = do_request("/api/ponto/registrar", method="POST", data=payload_senha_errada, token=token_colab1)
    assert s_err == 401, f"Esperado 401 para senha incorreta, recebido {s_err}: {r_err}"
    assert "Senha incorreta" in r_err["detail"]
    print("[PASS] Teste 3: Validação de Senha - Batida rejeitada quando senha está incorreta (HTTP 401).")

    # Teste 4: Colaborador 1 tenta registrar com senha correta -> Deve registrar com sucesso HTTP 200 OK
    # Usando data customizada em dia limpo
    from sqlalchemy import text
    from backend.database import get_connection
    dia_teste = "2026-11-20"
    with get_connection() as conn:
        conn.execute(
            text("DELETE FROM marcacoes WHERE colaborador_id = 1 AND data_hora_marcacao LIKE :dt_like"),
            {"dt_like": f"{dia_teste}%"},
        )
        conn.commit()

    payload_valido = {
        "colaborador_id": 1,
        "senha": "colab123",
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "data_hora_custom": f"{dia_teste}T08:00:00-03:00"
    }
    s_ok, r_ok = do_request("/api/ponto/registrar", method="POST", data=payload_valido, token=token_colab1)
    assert s_ok == 200, f"Esperado 200 para batida válida com senha, recebido {s_ok}: {r_ok}"
    assert "comprovante" in r_ok
    assert r_ok["comprovante"]["colaborador"] == "Victor Lacerda"
    print("[PASS] Teste 4: Batida legítima com confirmação de senha concluída com sucesso (HTTP 200).")

    # Teste 5: Validação Estrita - Tentativa de bater ponto omitindo campo senha -> Deve retornar HTTP 422
    payload_sem_senha = {
        "colaborador_id": 1,
        "tipo_coletor": "02"
    }
    s_422, r_422 = do_request("/api/ponto/registrar", method="POST", data=payload_sem_senha, token=token_colab1)
    assert s_422 == 422, f"Esperado 422 ao omitir senha, recebido {s_422}: {r_422}"
    print("[PASS] Teste 5: Validação Compulsória de Senha - Omissão de senha rejeitada com HTTP 422.")

    print("\nTODOS OS TESTES DA FEATURE 005 & 006 FORAM CONCLUÍDOS COM SUCESSO!")

if __name__ == "__main__":
    run_tests()
