"""
Testes de Integração — Ticket 3 (TASK-111 / Issue #112):
Coleta por Matrícula/CPF + PIN Numérico no Totem (Fallback Portaria 671).
"""
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_coleta_totem_fallback_pin_portaria671():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Login Admin
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    # 2. Configura PIN de ponto para o Colaborador 1 (Victor Lacerda, MAT-1001, CPF 12345678901)
    res_pin = client.post(
        "/api/colaboradores/1/pin",
        headers=admin_hdrs,
        json={"pin": "8899"}
    )
    assert res_pin.status_code == 200
    assert res_pin.json()["sucesso"] is True

    # 3. Pareia Totem na Filial (empresa_id 1)
    res_totem = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Portaria Social - Filial 1",
            "local_instalacao": "Portaria 01"
        }
    )
    assert res_totem.status_code == 201
    dados_totem = res_totem.json()
    totem_token = dados_totem["token"]
    totem_hdrs = {"X-Totem-Token": totem_token}

    # 4. Falha na autenticação do Totem
    res_unauth = client.post(
        "/api/totem/fallback-pin",
        headers={"X-Totem-Token": "token-invalido-fake"},
        json={"identificador": "MAT-1001", "pin": "8899"}
    )
    assert res_unauth.status_code == 401

    # 5. Colaborador inexistente
    res_not_found = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={"identificador": "MAT-9999", "pin": "8899"}
    )
    assert res_not_found.status_code in (400, 404)

    # 6. Colaborador sem PIN cadastrado (Colaborador 2, Mariana Costa, MAT-1002)
    res_no_pin = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={"identificador": "MAT-1002", "pin": "8899"}
    )
    assert res_no_pin.status_code in (400, 422)
    assert "PIN" in res_no_pin.json().get("detail", "")

    # 7. PIN incorreto para Colaborador 1
    res_bad_pin = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={"identificador": "MAT-1001", "pin": "0000"}
    )
    assert res_bad_pin.status_code in (400, 422)
    assert "PIN" in res_bad_pin.json().get("detail", "")

    # 8. Batida 1 com Sucesso por Matrícula
    res_ponto1 = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={
            "identificador": "MAT-1001",
            "pin": "8899",
            "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg==",
            "idempotency_key": "idemp-totem-01"
        }
    )
    assert res_ponto1.status_code == 200, res_ponto1.text
    p1 = res_ponto1.json()
    assert p1["sucesso"] is True
    assert p1["colaborador_id"] == 1
    assert p1["colaborador_nome"] == "Victor Lacerda"
    assert p1["primeiro_nome"] == "Victor"
    assert p1["nsr"] == 1
    assert "BIOMETRIA_FALLBACK_PIN" in p1["alerta_auditoria"]
    assert "DISPOSITIVO_NOVO" not in (p1.get("alerta_auditoria") or "")
    assert "score_facial" not in p1
    assert p1["comprovante"]["coletor"] == "Totem Compartilhado"
    assert p1["comprovante"]["reconhecimento_facial"] == "Foto de auditoria registrada (sem validação biométrica)"
    assert p1["comprovante"]["modo"] == "Online (Servidor Autoritativo)"
    assert p1["comprovante"]["geolocalizacao"]["latitude"] is not None

    hash1 = p1["hash_sha256"]

    # 9. Batida 2 com Sucesso por CPF formatado ("123.456.789-01")
    res_ponto2 = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={
            "identificador": "123.456.789-01",
            "pin": "8899",
            "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg==",
            "idempotency_key": "idemp-totem-02"
        }
    )
    assert res_ponto2.status_code == 200, res_ponto2.text
    p2 = res_ponto2.json()
    assert p2["sucesso"] is True
    assert p2["colaborador_id"] == 1
    assert p2["nsr"] == 2
    assert p2["comprovante"]["hash_anterior"] == hash1
    assert "BIOMETRIA_FALLBACK_PIN" in p2["alerta_auditoria"]

    # 10. Consulta marcações do colaborador pelo Admin
    res_marcs = client.get(
        "/api/marcacoes?colaborador_id=1",
        headers=admin_hdrs
    )
    assert res_marcs.status_code == 200
    lista = res_marcs.json()
    assert len(lista) == 2
    assert all(m["tipo_coletor"] == "05" for m in lista)
    assert all("BIOMETRIA_FALLBACK_PIN" in (m["alerta_auditoria"] or "") for m in lista)
    assert all("DISPOSITIVO_NOVO" not in (m["alerta_auditoria"] or "") for m in lista)
    assert all(m["reconhecimento_facial_score"] is None for m in lista)
