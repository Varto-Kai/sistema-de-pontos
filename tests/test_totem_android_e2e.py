"""
Testes E2E Automatizados — Ticket 03 (GitHub #136):
Validação ponta a ponta do fluxo do Totem Android Kiosk:
1. Pareamento de estação (/api/totem/parear) & Telemetria/Heartbeat (/api/totem/heartbeat)
2. Reconhecimento facial touchless (/api/totem/reconhecer-e-registrar) com coletor "05"
3. Fallback via PIN (/api/totem/fallback-pin) garantindo HTTP 200 (Portaria 671)
4. Sincronização em lote offline (/api/totem/sincronizar)
5. Ordenação sequencial de NSR, encadeamento SHA-256 e herança de geolocalização da filial.
"""
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente

SYNTHETIC_DEV_FRAME = (
    "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/"
    "2wBDAP//////////////////////////////////////////////"
    "////////////////////////////////////////wgALCAABAAEB"
    "AREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=_DEV_ANDROID_TOTEM"
)


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_totem_android_e2e_lifecycle():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Autenticação Admin e leitura das coordenadas da filial (empresa_id = 1)
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    conn = get_connection()
    empresa = conn.execute(
        "SELECT id, lat_sede, lng_sede FROM empresas WHERE id = 1"
    ).fetchone()
    conn.close()
    assert empresa is not None
    expected_lat = empresa["lat_sede"]
    expected_lng = empresa["lng_sede"]
    assert expected_lat is not None and expected_lng is not None

    # Prepara biometria facial (frame sintético) e PIN para o Colaborador 1
    res_bio = client.post(
        "/api/colaboradores/1/biometria",
        headers=admin_hdrs,
        json={"foto_base64": SYNTHETIC_DEV_FRAME, "consentimento_lgpd": True},
    )
    assert res_bio.status_code in (200, 201), res_bio.text

    res_pin = client.post(
        "/api/colaboradores/1/pin",
        headers=admin_hdrs,
        json={"pin": "4321"},
    )
    assert res_pin.status_code == 200, res_pin.text

    # 2. Pareamento da Estação Totem (/api/totem/parear)
    res_parear = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Android Portaria Central",
            "local_instalacao": "Recepção Matriz",
        },
    )
    assert res_parear.status_code == 201, res_parear.text
    parear_data = res_parear.json()
    assert parear_data["sucesso"] is True
    assert parear_data["token"].startswith("kiosk_sec_")
    totem_id = parear_data["totem_id"]
    totem_hdrs = {"X-Totem-Token": parear_data["token"]}

    # 3. Telemetria / Heartbeat (/api/totem/heartbeat) e verificação na frota
    res_hb = client.post(
        "/api/totem/heartbeat",
        headers=totem_hdrs,
        json={"bateria_nivel": 95, "versao_app": "1.0.0-android"},
    )
    assert res_hb.status_code == 200, res_hb.text
    hb_data = res_hb.json()
    assert hb_data["status"] == "ok"
    assert hb_data["totem_id"] == totem_id

    res_frota = client.get("/api/admin/totens?empresa_id=1", headers=admin_hdrs)
    assert res_frota.status_code == 200, res_frota.text
    frota = res_frota.json()
    totem_reg = next((t for t in frota if t["id"] == totem_id), None)
    assert totem_reg is not None
    assert totem_reg["is_online"] is True
    assert totem_reg["bateria_nivel"] == 95
    assert totem_reg["versao_app"] == "1.0.0-android"

    # 4. Reconhecimento Facial Touchless (/api/totem/reconhecer-e-registrar) — NSR 1
    res_face = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": SYNTHETIC_DEV_FRAME,
            "liveness_confirmado": True,
            "idempotency_key": "e2e-android-face-01",
        },
    )
    assert res_face.status_code == 200, res_face.text
    p1 = res_face.json()
    assert p1["sucesso"] is True
    assert p1["colaborador_id"] == 1
    assert p1["nsr"] == 1
    assert p1["score_facial"] >= 0.85
    assert p1["comprovante"]["coletor"] == "Totem Compartilhado"
    assert p1["comprovante"]["geolocalizacao"]["latitude"] == expected_lat
    assert p1["comprovante"]["geolocalizacao"]["longitude"] == expected_lng
    hash1 = p1["hash_sha256"]

    # 5. Fallback via PIN (/api/totem/fallback-pin) — Portaria 671 HTTP 200 — NSR 2
    res_fallback = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={
            "identificador": "MAT-1001",
            "pin": "4321",
            "foto_base64": SYNTHETIC_DEV_FRAME,
            "idempotency_key": "e2e-android-pin-02",
        },
    )
    assert res_fallback.status_code == 200, res_fallback.text
    p2 = res_fallback.json()
    assert p2["sucesso"] is True
    assert p2["colaborador_id"] == 1
    assert p2["nsr"] == 2
    assert p2["comprovante"]["hash_anterior"] == hash1
    assert "BIOMETRIA_FALLBACK_PIN" in (p2["alerta_auditoria"] or "")
    assert p2["comprovante"]["geolocalizacao"]["latitude"] == expected_lat
    assert p2["comprovante"]["geolocalizacao"]["longitude"] == expected_lng
    hash2 = p2["hash_sha256"]

    # 6. Sincronização em Lote Offline (/api/totem/sincronizar) — NSR 3 e 4
    lote_offline = {
        "batidas": [
            {
                "identificador": "MAT-1001",
                "pin": "4321",
                "foto_base64": SYNTHETIC_DEV_FRAME,
                "idempotency_key": "e2e-android-off-03",
                "data_hora_marcacao": "2026-11-18T12:00:00-03:00",
            },
            {
                "identificador": "123.456.789-01",
                "pin": "4321",
                "foto_base64": SYNTHETIC_DEV_FRAME,
                "idempotency_key": "e2e-android-off-04",
                "data_hora_marcacao": "2026-11-18T13:00:00-03:00",
            },
        ]
    }
    res_sync = client.post(
        "/api/totem/sincronizar",
        headers=totem_hdrs,
        json=lote_offline,
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    assert sync_data["sucesso"] is True
    assert sync_data["sincronizadas"] == 2
    d3, d4 = sync_data["detalhes"]
    assert d3["nsr"] == 3
    assert d3["hash_anterior"] == hash2
    assert d3["tipo_coletor"] == "05"
    assert d3["indicador_conexao"] == "1"
    assert d4["nsr"] == 4
    assert d4["hash_anterior"] == d3["hash_sha256"]
    assert d4["tipo_coletor"] == "05"
    assert d4["indicador_conexao"] == "1"

    # 7. Verificação final: NSR sequencial [1, 2, 3, 4], coletor "05" e localização herdada da filial
    res_marcs = client.get("/api/marcacoes?colaborador_id=1", headers=admin_hdrs)
    assert res_marcs.status_code == 200, res_marcs.text
    marcacoes = sorted(res_marcs.json(), key=lambda m: m["nsr"])
    assert [m["nsr"] for m in marcacoes] == [1, 2, 3, 4]
    assert all(m["tipo_coletor"] == "05" for m in marcacoes)
    assert all(m["latitude"] == expected_lat for m in marcacoes)
    assert all(m["longitude"] == expected_lng for m in marcacoes)
