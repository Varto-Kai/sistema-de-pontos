"""Testes de Integração — Prontuário Digital GED, Custódia SHA-256 & LGPD Art. 11 (Sprint 3)."""
import hashlib
import pytest
from fastapi.testclient import TestClient

from backend.core.exceptions import ForbiddenError
from backend.core.storage import resolve_storage_path
from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_ged_upload_rbac_lgpd_e_download_seguro(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@tangerino.com.br', 'admin123')['access_token']}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@tangerino.com.br', 'gestor123')['access_token']}"}
    colab1_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@tangerino.com.br', 'colab123')['access_token']}"}
    carlos_hdrs = {"Authorization": f"Bearer {_login(client, 'carlos@tangerino.com.br', 'carlos123')['access_token']}"}

    pdf_contrato = b"%PDF-1.4\nContrato CLT Joao Silva\n%%EOF"
    pdf_advertencia = b"%PDF-1.4\nRegistro Disciplinar Interno\n%%EOF"

    # Colaborador não pode fazer upload administrativo no GED -> 403
    r_forb = client.post(
        "/api/documentos/upload",
        headers=colab1_hdrs,
        data={"colaborador_id": "1", "categoria": "CONTRATO", "titulo": "Fake"},
        files={"arquivo": ("contrato.pdf", pdf_contrato, "application/pdf")},
    )
    assert r_forb.status_code == 403

    # Admin anexa contrato visível e advertência restrita ao RH/Gestor
    r_up1 = client.post(
        "/api/documentos/upload",
        headers=admin_hdrs,
        data={
            "colaborador_id": "1",
            "categoria": "CONTRATO",
            "titulo": "Contrato CLT Assinado",
            "visivel_colaborador": "true",
        },
        files={"arquivo": ("contrato_joao.pdf", pdf_contrato, "application/pdf")},
    )
    assert r_up1.status_code == 201, r_up1.text
    doc_contrato = r_up1.json()
    assert doc_contrato["hash_sha256"] == hashlib.sha256(pdf_contrato).hexdigest()

    r_up2 = client.post(
        "/api/documentos/upload",
        headers=admin_hdrs,
        data={
            "colaborador_id": "1",
            "categoria": "ADVERTENCIA",
            "titulo": "Advertência Interna",
            "visivel_colaborador": "false",
        },
        files={"arquivo": ("adv.pdf", pdf_advertencia, "application/pdf")},
    )
    assert r_up2.status_code == 201
    doc_adv_id = r_up2.json()["id"]

    # Colaborador 1 envia atestado médico (cria entrada ATESTADO em documentos_prontuario)
    r_at = client.post(
        "/api/atestados",
        headers=colab1_hdrs,
        data={
            "data_inicio": "2026-11-10",
            "data_fim": "2026-11-10",
            "justificativa": "Consulta oftalmológica",
            "cid": "H52",
        },
        files={"arquivo": ("atestado.pdf", b"%PDF-1.4\nAtestado H52\n%%EOF", "application/pdf")},
    )
    assert r_at.status_code == 201, r_at.text
    doc_atestado_id = r_at.json()["arquivo_id"]

    # Colaborador 1 lista GED -> vê CONTRATO e seu ATESTADO, mas NÃO vê ADVERTENCIA
    docs_c1 = client.get("/api/documentos", headers=colab1_hdrs).json()
    ids_c1 = {d["id"] for d in docs_c1}
    assert doc_contrato["id"] in ids_c1
    assert doc_atestado_id in ids_c1
    assert doc_adv_id not in ids_c1

    # Colaborador 1 não consegue baixar documento oculto (visivel_colaborador=0) -> 403
    assert client.get(f"/api/documentos/{doc_adv_id}/download", headers=colab1_hdrs).status_code == 403

    # Outro colaborador (Carlos) não acessa nem lista docs de colab 1 -> 403 / vazio
    assert client.get("/api/documentos?colaborador_id=1", headers=carlos_hdrs).status_code == 403
    assert client.get(f"/api/documentos/{doc_contrato['id']}/download", headers=carlos_hdrs).status_code == 403

    # Gestor (colab 2) vê CONTRATO e ADVERTENCIA da equipe, mas NUNCA vê ATESTADO (LGPD Art. 11)
    docs_gestor = client.get("/api/documentos?colaborador_id=1", headers=gestor_hdrs).json()
    ids_gestor = {d["id"] for d in docs_gestor}
    assert doc_contrato["id"] in ids_gestor
    assert doc_adv_id in ids_gestor
    assert doc_atestado_id not in ids_gestor
    assert client.get(f"/api/documentos/{doc_atestado_id}/download", headers=gestor_hdrs).status_code == 403

    # Admin consegue baixar tudo e gera log de auditoria LGPD
    r_dl = client.get(f"/api/documentos/{doc_contrato['id']}/download", headers=admin_hdrs)
    assert r_dl.status_code == 200
    assert r_dl.content == pdf_contrato

    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute(
            "SELECT COUNT(*) AS cnt FROM auditoria_lgpd WHERE acao = 'DOWNLOAD_DOCUMENTO_PRONTUARIO' AND recurso_id = ?",
            (str(doc_contrato["id"]),),
        )
        assert c.fetchone()["cnt"] >= 1
    finally:
        conn.close()

    # Path traversal bloqueado estritamente
    with pytest.raises(ForbiddenError):
        resolve_storage_path("../../Windows/System32/drivers/etc/hosts")
