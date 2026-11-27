"""
Testes de Integração — Ticket 4 (TASK-112 / Issue #113, atualizado em TASK-150 / Issue #163):
Desativação do simulador de reconhecimento facial e retorno HTTP 503 orientando ao PIN de Ponto.
"""
import pytest
from fastapi.testclient import TestClient

from backend.adapters import biometria as biometria_module
from backend.core.exceptions import ServiceUnavailableError
from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente

FOTO_VICTOR_REF = "data:image/jpeg;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7_VICTOR_FACE"


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_disabled_biometria_adapter_contrato():
    assert not hasattr(biometria_module, "LocalBiometriaAdapter")
    assert not hasattr(biometria_module, "_normalizar_vetor")

    adapter = biometria_module.DisabledBiometriaAdapter()

    with pytest.raises(ServiceUnavailableError) as exc_emb:
        adapter.extrair_embedding(FOTO_VICTOR_REF)
    assert exc_emb.value.status_code == 503
    assert "pin" in str(exc_emb.value.detail).lower()

    with pytest.raises(ServiceUnavailableError) as exc_sim:
        adapter.calcular_similaridade([0.1, 0.2], [0.1, 0.2])
    assert exc_sim.value.status_code == 503

    with pytest.raises(ServiceUnavailableError) as exc_liv:
        adapter.validar_liveness(FOTO_VICTOR_REF)
    assert exc_liv.value.status_code == 503


def test_reconhecimento_facial_desativado_retorna_503():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Login Admin e pareamento de Totem na Filial 1
    admin_auth = _login(client, "admin@kairos.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    res_totem = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={
            "empresa_id": 1,
            "nome": "Totem Entrada Principal",
            "local_instalacao": "Recepção",
        },
    )
    assert res_totem.status_code == 201
    totem_token = res_totem.json()["token"]
    totem_hdrs = {"X-Totem-Token": totem_token}

    # 2. Requisição sem token ou token inválido -> 401
    res_unauth = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers={"X-Totem-Token": "token-falso-123"},
        json={"foto_base64": FOTO_VICTOR_REF},
    )
    assert res_unauth.status_code == 401

    # 3. Requisição com token válido -> 503 orientando ao PIN e sem gravar marcação/NSR
    res_disabled = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={
            "foto_base64": FOTO_VICTOR_REF,
            "idempotency_key": "idemp-touchless-disabled-01",
        },
    )
    assert res_disabled.status_code == 503
    detail = res_disabled.json().get("detail", "").lower()
    assert "desativado" in detail
    assert "pin" in detail

    conn = get_connection()
    try:
        total_marcacoes = conn.execute("SELECT COUNT(*) AS total FROM marcacoes").fetchone()["total"]
        assert total_marcacoes == 0
    finally:
        conn.close()
