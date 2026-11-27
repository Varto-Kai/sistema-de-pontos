"""Testes de Integração — Admissão Digital Tokenizada & Efetivação ACID (Sprint 3)."""
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_admissao_digital_token_single_use_upload_e_efetivacao_acid(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    monkeypatch.setenv("FRONTEND_BASE_URL", "https://ponto.empresa.com.br")
    reset_ambiente()
    init_db()
    client = TestClient(app)

    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@kairos.com.br', 'admin123')['access_token']}"}
    colab_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@kairos.com.br', 'colab123')['access_token']}"}

    # Colaborador não cria admissão -> 403
    assert (
        client.post(
            "/api/admissoes",
            headers=colab_hdrs,
            json={
                "nome_candidato": "Invasor",
                "email_candidato": "inv@teste.com",
                "cargo": "Analista",
                "data_inicio_prevista": "2026-12-01",
            },
        ).status_code
        == 403
    )

    # Admin cria processo de admissão digital
    r_cria = client.post(
        "/api/admissoes",
        headers=admin_hdrs,
        json={
            "nome_candidato": "Marina Albuquerque",
            "email_candidato": "marina.albuquerque@kairos.local",
            "cargo": "Engenheira de Software",
            "departamento": "Tecnologia",
            "gestor_id": 2,
            "salario_proposto": 9500.0,
            "tipo_contrato": "CLT",
            "escala_tipo": "5x2",
            "data_inicio_prevista": "2026-12-01",
        },
    )
    assert r_cria.status_code == 201, r_cria.text
    proc = r_cria.json()
    raw_token = proc["token"]
    proc_id = proc["id"]
    assert proc["link_candidato"] == f"https://ponto.empresa.com.br/admissao/{raw_token}"

    # Token em texto puro não deve ser salvo no banco
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT token_hash FROM processos_admissao WHERE id = ?", (proc_id,))
        row = c.fetchone()
        assert row["token_hash"] != raw_token
        assert len(row["token_hash"]) == 64
    finally:
        conn.close()

    # Candidato consulta link público sem JWT
    r_pub = client.get(f"/api/admissoes/publico/{raw_token}")
    assert r_pub.status_code == 200, r_pub.text
    assert r_pub.json()["nome_candidato"] == "Marina Albuquerque"
    assert r_pub.json()["cargo"] == "Engenheira de Software"

    # Envio com CPF inválido falha -> 400
    r_bad_cpf = client.post(
        f"/api/admissoes/publico/{raw_token}/submeter",
        data={"cpf": "11111111111"},
    )
    assert r_bad_cpf.status_code == 400

    # Candidato envia ficha pré-admissional válida com documentos (multipart)
    r_sub = client.post(
        f"/api/admissoes/publico/{raw_token}/submeter",
        data={
            "cpf": "74185296355",
            "data_nascimento": "1995-08-20",
            "telefone": "11988887777",
            "endereco": "Av. Paulista, 1000",
        },
        files={
            "documento_identidade": ("rg_marina.pdf", b"%PDF-1.4\nRG Marina\n%%EOF", "application/pdf"),
            "comprovante_residencia": ("residencia.png", b"\x89PNG\r\n\x1a\nFakePNG", "image/png"),
        },
    )
    assert r_sub.status_code == 200, r_sub.text
    assert r_sub.json()["documentos_recebidos"] == 2

    # Garantia single-use: reutilização do link retorna 409 Conflict
    assert client.get(f"/api/admissoes/publico/{raw_token}").status_code == 409
    assert (
        client.post(
            f"/api/admissoes/publico/{raw_token}/submeter",
            data={"cpf": "74185296355"},
        ).status_code
        == 409
    )

    # Admin efetiva admissão ACID -> cria colaborador + transfere docs ao GED + provisiona férias + gera convite
    r_ef = client.post(
        f"/api/admissoes/{proc_id}/efetivar",
        headers=admin_hdrs,
        json={"enviar_convite": True, "role_convite": "colaborador"},
    )
    assert r_ef.status_code == 200, r_ef.text
    ef_data = r_ef.json()
    new_colab_id = ef_data["colaborador_id"]
    assert ef_data["documentos_transferidos"] == 2
    assert ef_data["convite"] and ef_data["convite"]["token"]

    # Dupla efetivação bloqueada -> 409
    assert client.post(f"/api/admissoes/{proc_id}/efetivar", headers=admin_hdrs).status_code == 409

    # Documentos agora constam no Prontuário GED do novo colaborador
    r_docs = client.get(f"/api/documentos?colaborador_id={new_colab_id}&categoria=ADMISSAO", headers=admin_hdrs)
    assert r_docs.status_code == 200
    assert len(r_docs.json()) == 2

    # Período aquisitivo provisionado automaticamente
    r_ferias = client.get(f"/api/ferias/saldo?colaborador_id={new_colab_id}", headers=admin_hdrs)
    assert r_ferias.status_code == 200
    assert len(r_ferias.json()["periodos_aquisitivos"]) == 1
    assert r_ferias.json()["periodos_aquisitivos"][0]["inicio_periodo"] == "2026-12-01"

    # Processo expirado não pode ser usado
    r_cria2 = client.post(
        "/api/admissoes",
        headers=admin_hdrs,
        json={
            "nome_candidato": "Expirado Teste",
            "email_candidato": "expirado@kairos.local",
            "cargo": "Analista",
            "data_inicio_prevista": "2026-12-10",
        },
    )
    exp_token = r_cria2.json()["token"]
    exp_id = r_cria2.json()["id"]
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute(
            "UPDATE processos_admissao SET expira_em = '2020-01-01 00:00:00' WHERE id = ?",
            (exp_id,),
        )
        conn.commit()
    finally:
        conn.close()
    assert client.get(f"/api/admissoes/publico/{exp_token}").status_code == 400
