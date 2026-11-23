"""
Testes de Integração — Ticket 4 (TASK-112 / Issue #113):
Reconhecimento Facial Touchless Server-Side com Prova de Vida (Liveness) e Cooldown.
"""
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente

FOTO_VICTOR_REF = "data:image/jpeg;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7_VICTOR_FACE"
FOTO_OUTRA_PESSOA = "data:image/jpeg;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7_OUTRO_ROSTO"
FOTO_SPOOF = "data:image/jpeg;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7_FAKE_SPOOF_PRINT"


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_reconhecimento_facial_touchless_lifecycle():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Login Admin
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    # 2. Cadastra biometria facial de referência para Colaborador 1 (Victor Lacerda)
    res_bio = client.post(
        "/api/colaboradores/1/biometria",
        headers=admin_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "consentimento_lgpd": True
        }
    )
    assert res_bio.status_code in (200, 201)
    assert res_bio.json()["sucesso"] is True

    # 3. Pareia Totem na Filial 1
    res_totem = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Entrada Principal",
            "local_instalacao": "Recepção"
        }
    )
    assert res_totem.status_code == 201
    totem_token = res_totem.json()["token"]
    totem_hdrs = {"X-Totem-Token": totem_token}

    # 4. Requisição sem token ou token inválido -> 401
    res_unauth = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers={"X-Totem-Token": "token-falso-123"},
        json={"foto_base64": FOTO_VICTOR_REF}
    )
    assert res_unauth.status_code == 401

    # 5. Tentativa de Spoofing / Falha no Liveness -> 400 ou 422
    res_spoof = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={"foto_base64": FOTO_SPOOF}
    )
    assert res_spoof.status_code in (400, 422)
    assert "vida" in res_spoof.json().get("detail", "").lower() or "liveness" in res_spoof.json().get("detail", "").lower()

    # 6. Rosto desconhecido / não cadastrado na empresa -> 400 ou 422 com orientação de PIN
    res_unknown = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={"foto_base64": FOTO_OUTRA_PESSOA}
    )
    assert res_unknown.status_code in (400, 422)
    assert "não reconhecida" in res_unknown.json().get("detail", "").lower() or "pin" in res_unknown.json().get("detail", "").lower()

    # 7. Reconhecimento Touchless com Sucesso para Colaborador 1
    res_match = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "idempotency_key": "idemp-touchless-01"
        }
    )
    assert res_match.status_code == 200, res_match.text
    dados1 = res_match.json()
    assert dados1["sucesso"] is True
    assert dados1["colaborador_id"] == 1
    assert dados1["colaborador_nome"] == "Victor Lacerda"
    assert dados1["primeiro_nome"] == "Victor"
    assert dados1["nsr"] == 1
    assert dados1["score_facial"] >= 0.85
    assert "DISPOSITIVO_NOVO" not in (dados1.get("alerta_auditoria") or "")
    expected_match_txt = f"Autenticado (Match {round(dados1['score_facial'] * 100, 1)}%)"
    assert dados1["comprovante"]["reconhecimento_facial"] == expected_match_txt
    assert dados1["comprovante"]["coletor"] == "Totem Compartilhado"
    assert dados1["comprovante"]["geolocalizacao"]["latitude"] is not None
    hash1 = dados1["hash_sha256"]

    # 7b. Replay idempotente preserva score_facial e comprovante exatos sem novo NSR
    res_replay = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "idempotency_key": "idemp-touchless-01"
        }
    )
    assert res_replay.status_code == 200
    dados_replay = res_replay.json()
    assert dados_replay["nsr"] == 1
    assert dados_replay["score_facial"] == dados1["score_facial"]
    assert dados_replay["comprovante"]["reconhecimento_facial"] == expected_match_txt

    # 8. Batida subsequente em curto intervalo (< 60s) -> Gravada livremente com POSSIVEL_DUPLICIDADE (Portaria 671)
    res_match2 = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "idempotency_key": "idemp-touchless-02"
        }
    )
    assert res_match2.status_code == 200, res_match2.text
    dados2 = res_match2.json()
    assert dados2["sucesso"] is True
    assert dados2["colaborador_id"] == 1
    assert dados2["nsr"] == 2
    assert dados2["comprovante"]["hash_anterior"] == hash1
    assert "POSSIVEL_DUPLICIDADE" in (dados2["alerta_auditoria"] or "")

    # 9. Colaborador inativo deve ser rejeitado com HTTP 400 no reconhecimento facial
    conn = get_connection()
    conn.execute("UPDATE colaboradores SET status_contratual = 'INATIVO' WHERE id = 1")
    conn.commit()
    conn.close()

    res_inativo = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "idempotency_key": "idemp-touchless-inativo"
        }
    )
    assert res_inativo.status_code == 400
    detail_inativo = res_inativo.json().get("detail", "").lower()
    assert "inativo" in detail_inativo or "nenhuma biometria" in detail_inativo
