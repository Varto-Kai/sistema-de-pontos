"""
Testes de Integração — Ticket 6 (TASK-114 / Issue #115):
Auditoria Visual do Totem no Painel do DP, Comprovante Digital e Minimização LGPD.
"""
import pytest
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente

FOTO_VICTOR_PUNCH = "data:image/jpeg;base64,/9j/4AAQSkZJRg==_VICTOR_TOTEM_AUDIT"


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_auditoria_visual_comprovante_digital_lgpd():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # 1. Autenticações
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}

    colab1_auth = _login(client, "colaborador@tangerino.com.br", "colab123")
    colab1_hdrs = {"Authorization": f"Bearer {colab1_auth['access_token']}"}

    colab2_auth = _login(client, "carlos@tangerino.com.br", "carlos123")
    colab2_hdrs = {"Authorization": f"Bearer {colab2_auth['access_token']}"}

    # 2. Cadastra biometria para Colaborador 1 e pareia Totem
    client.post(
        "/api/colaboradores/1/biometria",
        headers=admin_hdrs,
        json={"foto_base64": FOTO_VICTOR_PUNCH, "consentimento_lgpd": True}
    )

    res_totem = client.post(
        "/api/totem/parear",
        headers=admin_hdrs,
        json={"empresa_id": 1, "nome": "Totem Sede", "local_instalacao": "Portaria A"}
    )
    totem_token = res_totem.json()["token"]
    totem_hdrs = {"X-Totem-Token": totem_token}

    # 3. Registra ponto touchless no totem
    res_punch = client.post(
        "/api/totem/reconhecer-e-registrar",
        headers=totem_hdrs,
        json={"foto_base64": FOTO_VICTOR_PUNCH}
    )
    assert res_punch.status_code == 200
    dados_punch = res_punch.json()
    nsr_criado = dados_punch["nsr"]

    # 4. Localiza o id da marcação
    res_list = client.get("/api/marcacoes?colaborador_id=1", headers=admin_hdrs)
    assert res_list.status_code == 200
    marcacao = next(m for m in res_list.json() if m["nsr"] == nsr_criado)
    marcacao_id = marcacao["id"]

    # 5. Colaborador 2 (Mariana) tenta inspecionar a foto de Victor -> 403 Forbidden (LGPD Art. 11)
    res_forbidden = client.get(
        f"/api/marcacoes/{marcacao_id}/comprovante-visual",
        headers=colab2_hdrs
    )
    assert res_forbidden.status_code == 403

    # 6. Colaborador 1 (Victor) consulta seu próprio comprovante visual -> 200 OK
    res_self = client.get(
        f"/api/marcacoes/{marcacao_id}/comprovante-visual",
        headers=colab1_hdrs
    )
    assert res_self.status_code == 200
    dados_visuais = res_self.json()
    assert dados_visuais["id"] == marcacao_id
    assert dados_visuais["nsr"] == nsr_criado
    assert dados_visuais["colaborador_id"] == 1
    assert dados_visuais["colaborador_nome"] == "Victor Lacerda"
    assert dados_visuais["tipo_coletor"] == "05"
    assert dados_visuais["coletor_nome"] == "Totem Compartilhado"
    assert dados_visuais["foto_base64"] == FOTO_VICTOR_PUNCH
    assert dados_visuais["reconhecimento_facial_score"] >= 0.85
    assert dados_visuais["hash_sha256"] is not None

    # 7. Admin/DP consulta o comprovante visual de auditoria -> 200 OK
    res_admin = client.get(
        f"/api/marcacoes/{marcacao_id}/comprovante-visual",
        headers=admin_hdrs
    )
    assert res_admin.status_code == 200
    assert res_admin.json()["foto_base64"] == FOTO_VICTOR_PUNCH

    # 8. Consulta marcação inexistente -> 404
    res_not_found = client.get(
        "/api/marcacoes/99999/comprovante-visual",
        headers=admin_hdrs
    )
    assert res_not_found.status_code == 404

    # 9. Batida via PIN fallback com foto de auditoria não deve fabricar score facial
    client.post("/api/colaboradores/1/pin", headers=admin_hdrs, json={"pin": "4321"})
    res_pin = client.post(
        "/api/totem/fallback-pin",
        headers=totem_hdrs,
        json={"identificador": "MAT-1001", "pin": "4321", "foto_base64": FOTO_VICTOR_PUNCH}
    )
    assert res_pin.status_code == 200
    nsr_pin = res_pin.json()["nsr"]
    res_list2 = client.get("/api/marcacoes?colaborador_id=1", headers=admin_hdrs)
    marc_pin = next(m for m in res_list2.json() if m["nsr"] == nsr_pin)
    res_pin_visual = client.get(
        f"/api/marcacoes/{marc_pin['id']}/comprovante-visual",
        headers=admin_hdrs
    )
    assert res_pin_visual.status_code == 200
    assert res_pin_visual.json()["reconhecimento_facial_score"] is None
