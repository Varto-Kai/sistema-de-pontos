"""
Testes de Integração — Ticket 1 (TASK-109 / Issue #110):
Cadastramento Biométrico Facial, Extração de Embeddings e PIN de Ponto no Perfil do Colaborador.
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


def test_cadastramento_biometrico_e_pin_lifecycle():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    # Autenticações
    admin_auth = _login(client, "admin@tangerino.com.br", "admin123")
    colab_auth = _login(client, "colaborador@tangerino.com.br", "colab123")
    admin_hdrs = {"Authorization": f"Bearer {admin_auth['access_token']}"}
    colab_hdrs = {"Authorization": f"Bearer {colab_auth['access_token']}"}

    colab_id = colab_auth["usuario"]["colaborador_id"]
    assert colab_id is not None

    # 1. Verifica status inicial da biometria: não cadastrada
    res_status = client.get(f"/api/colaboradores/{colab_id}/biometria-status", headers=colab_hdrs)
    assert res_status.status_code == 200
    dados_status = res_status.json()
    assert dados_status["tem_biometria"] is False
    assert dados_status["tem_pin"] is False

    # 2. Configura PIN de ponto numérico (deve ter entre 4 e 6 dígitos numéricos)
    # 2.1 Rejeita PIN alfanumérico ou fora de 4 a 6 dígitos
    res_bad_pin = client.post(
        f"/api/colaboradores/{colab_id}/pin",
        headers=colab_hdrs,
        json={"pin": "abcd"}
    )
    assert res_bad_pin.status_code in (400, 422)

    res_short_pin = client.post(
        f"/api/colaboradores/{colab_id}/pin",
        headers=colab_hdrs,
        json={"pin": "12"}
    )
    assert res_short_pin.status_code in (400, 422)

    # 2.2 Define PIN válido "1234"
    res_ok_pin = client.post(
        f"/api/colaboradores/{colab_id}/pin",
        headers=colab_hdrs,
        json={"pin": "1234"}
    )
    assert res_ok_pin.status_code == 200
    assert res_ok_pin.json()["sucesso"] is True

    # 3. Cadastra Biometria Facial
    # 3.1 Rejeita sem consentimento LGPD explícito
    foto_dummy = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP..."
    res_no_consent = client.post(
        f"/api/colaboradores/{colab_id}/biometria",
        headers=colab_hdrs,
        json={
            "foto_base64": foto_dummy,
            "consentimento_lgpd": False
        }
    )
    assert res_no_consent.status_code in (400, 422)

    # 3.2 Cadastra com sucesso com consentimento LGPD
    res_biometria = client.post(
        f"/api/colaboradores/{colab_id}/biometria",
        headers=colab_hdrs,
        json={
            "foto_base64": foto_dummy,
            "consentimento_lgpd": True
        }
    )
    assert res_biometria.status_code == 200
    body_bio = res_biometria.json()
    assert body_bio["sucesso"] is True
    assert body_bio["colaborador_id"] == colab_id
    assert "vetor_dimensoes" in body_bio
    assert body_bio["vetor_dimensoes"] > 0

    # 4. Status agora reflete biometria e PIN ativos
    res_status_pos = client.get(f"/api/colaboradores/{colab_id}/biometria-status", headers=colab_hdrs)
    assert res_status_pos.status_code == 200
    dados_pos = res_status_pos.json()
    assert dados_pos["tem_biometria"] is True
    assert dados_pos["tem_pin"] is True

    # 5. Verifica isolamento de dados no banco (LGPD Art. 11)
    conn = get_connection()
    try:
        bio_row = conn.execute(
            "SELECT * FROM colaboradores_biometria_facial WHERE colaborador_id = ?",
            (colab_id,)
        ).fetchone()
        assert bio_row is not None
        # O vetor deve existir armazenado
        assert bio_row["embedding_vetor"] is not None

        colab_row = conn.execute(
            "SELECT pin_ponto_hash FROM colaboradores WHERE id = ?",
            (colab_id,)
        ).fetchone()
        assert colab_row is not None
        assert colab_row["pin_ponto_hash"] is not None
        # O hash não pode ser texto claro "1234"
        assert colab_row["pin_ponto_hash"] != "1234"
    finally:
        conn.close()

    # 6. Admin também pode atualizar PIN e biometria de qualquer colaborador
    res_admin_pin = client.post(
        f"/api/colaboradores/{colab_id}/pin",
        headers=admin_hdrs,
        json={"pin": "5678"}
    )
    assert res_admin_pin.status_code == 200

    # 7. Outro colaborador comum não pode alterar dados de terceiro (Bloqueio de acesso cruzado)
    # Criamos ou usamos outro colaborador para testar
    outro_token = _login(client, "admin@tangerino.com.br", "admin123")["access_token"]
    # Cria novo colaborador
    novo_c = client.post(
        "/api/colaboradores",
        headers=admin_hdrs,
        json={
            "nome": "Colaborador B",
            "cpf": "52998224725",
            "cargo": "Analista",
            "departamento": "TI"
        }
    ).json()
    novo_id = novo_c["id"]

    # Colaborador A tentando mudar PIN do Colaborador B -> HTTP 403 Forbidden
    res_forb = client.post(
        f"/api/colaboradores/{novo_id}/pin",
        headers=colab_hdrs,
        json={"pin": "9999"}
    )
    assert res_forb.status_code == 403
