"""Testes de Integração e Regras de Negócio — Gestão de Colaboradores & Ciclo Contratual (Sprint 1)."""
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.database import get_connection
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_crud_colaboradores_rbac_salario_e_desligamento():
    reset_ambiente()
    client = TestClient(app)

    admin_token = _login(client, "admin@kairos.com.br", "admin123")["access_token"]
    gestor_token = _login(client, "gestor@kairos.com.br", "gestor123")["access_token"]
    colab_token = _login(client, "colaborador@kairos.com.br", "colab123")["access_token"]

    admin_hdrs = {"Authorization": f"Bearer {admin_token}"}
    gestor_hdrs = {"Authorization": f"Bearer {gestor_token}"}
    colab_hdrs = {"Authorization": f"Bearer {colab_token}"}

    # Colaborador tentando criar colaborador -> HTTP 403
    r_forb = client.post(
        "/api/colaboradores",
        headers=colab_hdrs,
        json={"nome": "Bloqueado", "cpf": "52998224725"},
    )
    assert r_forb.status_code == 403

    # CPF inválido -> HTTP 400
    r_bad_cpf = client.post(
        "/api/colaboradores",
        headers=admin_hdrs,
        json={"nome": "CPF Invalido", "cpf": "11111111111"},
    )
    assert r_bad_cpf.status_code == 400

    # Admin cria novo colaborador com envio de convite e salário base
    r_create = client.post(
        "/api/colaboradores",
        headers=admin_hdrs,
        json={
            "nome": "Fernanda Nogueira",
            "cpf": "52998224725",
            "email": "fernanda.nogueira@kairos.com.br",
            "cargo": "Analista Contábil",
            "departamento": "Financeiro",
            "gestor_id": 2,
            "salario_base": 6800.50,
            "tipo_contrato": "CLT",
            "data_admissao": "2026-04-01",
            "enviar_convite": True,
            "role_convite": "colaborador",
        },
    )
    assert r_create.status_code == 201, r_create.text
    created = r_create.json()
    new_id = created["id"]
    assert created["salario_base"] == 6800.50
    assert created["status_contratual"] == "ATIVO"
    assert "convite" in created and created["convite"]["token"]

    # Duplicidade de CPF -> HTTP 409
    r_dup = client.post(
        "/api/colaboradores",
        headers=admin_hdrs,
        json={"nome": "Duplicado", "cpf": "52998224725"},
    )
    assert r_dup.status_code == 409

    # RBAC Salário: Admin enxerga salario_base; Gestor da equipe NÃO enxerga salario_base
    r_list_admin = client.get("/api/colaboradores?departamento=Financeiro", headers=admin_hdrs)
    assert r_list_admin.status_code == 200
    assert len(r_list_admin.json()) == 1
    assert r_list_admin.json()[0]["salario_base"] == 6800.50

    r_list_gestor = client.get(f"/api/colaboradores/{new_id}", headers=gestor_hdrs)
    assert r_list_gestor.status_code == 200
    assert "salario_base" not in r_list_gestor.json()

    # Colaborador só enxerga a si mesmo
    r_list_colab = client.get("/api/colaboradores", headers=colab_hdrs)
    assert r_list_colab.status_code == 200
    assert len(r_list_colab.json()) == 1
    assert r_list_colab.json()[0]["id"] == 1
    assert "salario_base" not in r_list_colab.json()[0]

    # Fernanda conclui onboarding pelo convite gerado
    onb = client.post(
        "/api/auth/invites/complete",
        json={
            "token": created["convite"]["token"],
            "senha": "Fernanda2026Strong",
            "confirmacao_senha": "Fernanda2026Strong",
            "termo_lgpd_versao": "1.0-2026",
        },
    )
    assert onb.status_code == 200, onb.text
    fernanda_token = onb.json()["access_token"]
    fernanda_hdrs = {"Authorization": f"Bearer {fernanda_token}"}

    # Insere credencial offline simulada para validar revogação no desligamento
    with get_connection() as conn:
        conn.execute(
            text("""
                INSERT INTO credenciais_offline (id, colaborador_id, device_id, emitida_em, expira_em, revogada)
                VALUES ('cred-fernanda-1', :cid, 'dev-01', '2026-04-01T10:00:00Z', '2026-05-01T10:00:00Z', 0)
            """),
            {"cid": new_id},
        )
        conn.commit()

    # Token de Fernanda válido antes do desligamento
    assert client.get(f"/api/colaboradores/{new_id}", headers=fernanda_hdrs).status_code == 200

    # Admin atualiza cargo
    r_upd = client.put(
        f"/api/colaboradores/{new_id}",
        headers=admin_hdrs,
        json={"cargo": "Analista Contábil Sênior", "salario_base": 7500.0},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["cargo"] == "Analista Contábil Sênior"

    # Admin desliga Fernanda -> usuário inativo, token_version incrementada, credencial offline revogada
    r_desl = client.patch(
        f"/api/colaboradores/{new_id}/status",
        headers=admin_hdrs,
        json={"status": "DESLIGADO", "motivo": "Rescisão contratual"},
    )
    assert r_desl.status_code == 200, r_desl.text
    assert r_desl.json()["status_contratual"] == "DESLIGADO"
    assert r_desl.json()["revogacao_acessos"]["usuario_revogado"] is True
    assert r_desl.json()["revogacao_acessos"]["credenciais_revogadas"] == 1

    # JWT emitido antes do desligamento passa a retornar 401
    r_after = client.get(f"/api/colaboradores/{new_id}", headers=fernanda_hdrs)
    assert r_after.status_code == 401
