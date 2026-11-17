"""
Testes de Integração — Ticket 5 (TASK-113 / Issue #114):
Modo de Contingência Offline no Totem e Sincronização em Lote (Portaria 671).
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


def test_totem_contingencia_offline_sincronizacao():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Login Admin
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    # 2. Configura PIN de ponto para Colaborador 1 (Victor Lacerda, MAT-1001, CPF 12345678901)
    res_pin = client.post(
        "/api/colaboradores/1/pin",
        headers=admin_hdrs,
        json={"pin": "7788"}
    )
    assert res_pin.status_code in (200, 201)

    # 3. Pareia Totem na Filial 1
    res_totem = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Portaria Secundária",
            "local_instalacao": "Acesso B"
        }
    )
    assert res_totem.status_code == 201
    totem_token = res_totem.json()["token"]
    totem_hdrs = {"X-Totem-Token": totem_token}

    # 4. Requisição sem autenticação de Totem -> 401
    res_unauth = client.post(
        "/api/totem/sincronizar",
        headers={"X-Totem-Token": "token-falso-offline"},
        json={"batidas": []}
    )
    assert res_unauth.status_code == 401

    # 5. Sincronização em Lote de Batidas Offline acumuladas pelo tablet
    lote_offline = {
        "batidas": [
            {
                "identificador": "MAT-1001",
                "pin": "7788",
                "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg==_OFFLINE_1",
                "idempotency_key": "idemp-off-totem-01",
                "data_hora_marcacao": "2026-11-17T08:02:15-03:00"
            },
            {
                "identificador": "12345678901",
                "pin": "7788",
                "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg==_OFFLINE_2",
                "idempotency_key": "idemp-off-totem-02",
                "data_hora_marcacao": "2026-11-17T12:05:40-03:00"
            }
        ]
    }

    res_sync = client.post(
        "/api/totem/sincronizar",
        headers=totem_hdrs,
        json=lote_offline
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    assert sync_data["sucesso"] is True
    assert sync_data["sincronizadas"] == 2
    assert len(sync_data["detalhes"]) == 2

    d1 = sync_data["detalhes"][0]
    d2 = sync_data["detalhes"][1]
    assert d1["nsr"] == 1
    assert d2["nsr"] == 2
    assert d2["hash_anterior"] == d1["hash_sha256"]
    assert d1["indicador_conexao"] == "1" # Offline
    assert d1["tipo_coletor"] == "05"     # Totem

    # 6. Reenvio do mesmo lote (Idempotência Portaria 671)
    res_sync_idemp = client.post(
        "/api/totem/sincronizar",
        headers=totem_hdrs,
        json=lote_offline
    )
    assert res_sync_idemp.status_code == 200
    assert res_sync_idemp.json()["sincronizadas"] == 2

    # 7. Verifica listagem de marcações
    res_marc = client.get("/api/marcacoes?colaborador_id=1", headers=admin_hdrs)
    assert res_marc.status_code == 200
    lista = res_marc.json()
    assert len(lista) == 2
    assert all(m["tipo_coletor"] == "05" for m in lista)
    assert all(m["indicador_conexao"] == "1" for m in lista)
