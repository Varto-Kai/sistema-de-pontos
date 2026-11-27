"""
Testes de Integração — Ticket 5 (TASK-113 / Issue #114):
Modo de Contingência Offline no Totem e Sincronização em Lote (Portaria 671).
"""
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_totem_contingencia_offline_sincronizacao():
    reset_ambiente()
    client = TestClient(app)

    # 1. Login Admin
    admin_auth = _login(client, "admin@kairos.com.br", "admin123")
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
    assert sync_data["falhas"] == []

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
    assert all("DISPOSITIVO_NOVO" not in (m["alerta_auditoria"] or "") for m in lista)

    # 8. Lote misto fora de ordem cronológica + falhas por item (índice original 0-based e codigo_erro fechado)
    from sqlalchemy import text
    with get_connection() as conn:
        conn.execute(text("UPDATE colaboradores SET status_contratual = 'INATIVO' WHERE id = 3"))
        conn.commit()

    lote_misto = {
        "batidas": [
            {
                "identificador": "MAT-9999",
                "pin": "7788",
                "idempotency_key": "idemp-off-fail-0",
                "data_hora_marcacao": "2026-11-18T08:00:00-03:00"
            },
            {
                "identificador": "MAT-1001",
                "pin": "7788",
                "idempotency_key": "idemp-off-ok-later",
                "data_hora_marcacao": "2026-11-18T12:00:00-03:00"
            },
            {
                "identificador": "MAT-1001",
                "pin": "0000",
                "idempotency_key": "idemp-off-fail-2",
                "data_hora_marcacao": "2026-11-18T09:00:00-03:00"
            },
            {
                "identificador": "MAT-1002",
                "pin": "7788",
                "idempotency_key": "idemp-off-fail-3",
                "data_hora_marcacao": "2026-11-18T10:00:00-03:00"
            },
            {
                "identificador": "MAT-1003",
                "pin": "7788",
                "idempotency_key": "idemp-off-fail-4",
                "data_hora_marcacao": "timestamp-malformado"
            },
            {
                "identificador": "MAT-1001",
                "pin": "7788",
                "idempotency_key": "idemp-off-ok-earlier",
                "data_hora_marcacao": "2026-11-18T07:30:00-03:00"
            },
        ]
    }

    res_misto = client.post("/api/totem/sincronizar", headers=totem_hdrs, json=lote_misto)
    assert res_misto.status_code == 200, res_misto.text
    misto = res_misto.json()
    assert misto["sucesso"] is True
    assert misto["total_enviadas"] == 6
    assert misto["sincronizadas"] == 2
    assert [d["idempotency_key"] for d in misto["detalhes"]] == [
        "idemp-off-ok-earlier",
        "idemp-off-ok-later",
    ]
    assert misto["detalhes"][0]["nsr"] < misto["detalhes"][1]["nsr"]

    falhas_por_chave = {f["idempotency_key"]: f for f in misto["falhas"]}
    assert set(falhas_por_chave.keys()) == {
        "idemp-off-fail-0",
        "idemp-off-fail-2",
        "idemp-off-fail-3",
        "idemp-off-fail-4",
    }
    assert falhas_por_chave["idemp-off-fail-0"]["index"] == 0
    assert falhas_por_chave["idemp-off-fail-0"]["codigo_erro"] == "COLABORADOR_NAO_ENCONTRADO"
    assert falhas_por_chave["idemp-off-fail-2"]["index"] == 2
    assert falhas_por_chave["idemp-off-fail-2"]["codigo_erro"] == "PIN_INCORRETO"
    assert falhas_por_chave["idemp-off-fail-3"]["index"] == 3
    assert falhas_por_chave["idemp-off-fail-3"]["codigo_erro"] == "PIN_NAO_CADASTRADO"
    assert falhas_por_chave["idemp-off-fail-4"]["index"] == 4
    assert falhas_por_chave["idemp-off-fail-4"]["codigo_erro"] == "COLABORADOR_INATIVO"
