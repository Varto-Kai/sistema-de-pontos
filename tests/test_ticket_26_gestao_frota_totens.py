"""
Testes de Integração — Ticket 2 (TASK-110 / Issue #111):
Gestão da Frota de Totens, Pareamento de Estações Multi-Filiais e Telemetria de Heartbeat.
"""
import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_gestao_frota_totens_lifecycle():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Autenticação Admin
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    colab_auth = _login(client, "colaborador@tangerino.com.br", "colab123")
    colab_hdrs = {"Authorization": f"Bearer {colab_auth['access_token']}"}

    # 2. Colaborador comum não pode parear ou gerenciar totens (RBAC 403)
    res_forb = client.post(
        "/api/totem/parear",
        headers=colab_hdrs,
        json={"empresa_id": 1, "nome": "Tablet Recepção", "local_instalacao": "Portaria 1"}
    )
    assert res_forb.status_code == 403

    # 3. Admin pareia um novo Totem vinculado à Filial (empresa_id 1)
    res_parear = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Portaria Social - Filial Campinas",
            "local_instalacao": "Recepção Térreo"
        }
    )
    assert res_parear.status_code == 201
    dados_totem = res_parear.json()
    assert dados_totem["sucesso"] is True
    assert "token" in dados_totem and len(dados_totem["token"]) > 20
    assert "identificador_dispositivo" in dados_totem
    totem_id = dados_totem["totem_id"]
    station_token = dados_totem["token"]

    totem_hdrs = {"X-Totem-Token": station_token}

    # 4. Totem envia Heartbeat periódico a cada 60s
    res_hb = client.post(
        "/api/totem/heartbeat",
        headers=totem_hdrs,
        json={
            "bateria_nivel": 94,
            "versao_app": "1.0.0"
        }
    )
    assert res_hb.status_code == 200
    assert res_hb.json()["status"] == "ok"
    assert "timestamp_servidor" in res_hb.json()

    # 5. Admin lista a frota de totens no painel administrativo
    res_frota = client.get("/api/admin/totens", headers=admin_hdrs)
    assert res_frota.status_code == 200
    frota = res_frota.json()
    assert len(frota) >= 1
    totem_item = next(t for t in frota if t["id"] == totem_id)
    assert totem_item["nome"] == "Totem Portaria Social - Filial Campinas"
    assert totem_item["is_online"] is True
    assert totem_item["bateria_nivel"] == 94
    assert totem_item["ativo"] is True

    # 6. Admin pode revogar o totem
    res_revogar = client.patch(f"/api/admin/totens/{totem_id}/revogar", headers=admin_hdrs)
    assert res_revogar.status_code == 200
    assert res_revogar.json()["sucesso"] is True

    # 7. Após revogação, requisições com o token do totem são rejeitadas (HTTP 401 Unauthorized)
    res_hb_revogado = client.post(
        "/api/totem/heartbeat",
        headers=totem_hdrs,
        json={"bateria_nivel": 93}
    )
    assert res_hb_revogado.status_code == 401
