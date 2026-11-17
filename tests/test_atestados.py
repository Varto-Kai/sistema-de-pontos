"""Testes de Integração — Atestados Médicos no PTRP, Sigilo LGPD Art. 11 & Event Sourcing (Sprint 1)."""
import pytest
from fastapi.testclient import TestClient

from backend.core.exceptions import ForbiddenError
from backend.core.storage import resolve_storage_path
from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_storage_path_traversal_guard(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    with pytest.raises(ForbiddenError):
        resolve_storage_path("../../etc/passwd")
    with pytest.raises(ForbiddenError):
        resolve_storage_path("../segredo.pdf")


def test_submissao_atestado_sigilo_lgpd_event_sourcing_e_abono_multidia(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    colab_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@tangerino.com.br', 'colab123')}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@tangerino.com.br', 'gestor123')}"}
    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@tangerino.com.br', 'admin123')}"}

    pdf_bytes = b"%PDF-1.4\n%Mock Atestado Medico Kairos\n%%EOF"
    r_sub = client.post(
        "/api/atestados",
        headers=colab_hdrs,
        data={
            "data_inicio": "2026-05-11",
            "data_fim": "2026-05-13",
            "justificativa": "Lombalgia aguda com repouso de 3 dias",
            "cid": "M54.5",
            "nome_medico": "Dr. House",
            "crm_medico": "CRM-SP 12345",
        },
        files={"arquivo": ("atestado_lombalgia.pdf", pdf_bytes, "application/pdf")},
    )
    assert r_sub.status_code == 201, r_sub.text
    atestado = r_sub.json()
    atestado_id = atestado["id"]
    assert atestado["cid"] == "M54.5"
    assert atestado["status"] == "PENDENTE"

    # Verifica Event Store stream `atestado-{id}` (Event Sourcing)
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT event_type, version FROM event_store WHERE stream_id = ? ORDER BY version",
        (f"atestado-{atestado_id}",),
    )
    evts = [dict(r) for r in c.fetchall()]
    conn.close()
    assert len(evts) == 1
    assert evts[0]["event_type"] == "AtestadoSubmetido"

    # Titular enxerga próprios atestados com CID
    r_meus = client.get("/api/atestados/meus", headers=colab_hdrs)
    assert r_meus.status_code == 200
    assert r_meus.json()[0]["cid"] == "M54.5"

    # Sigilo Médico LGPD Art. 11: Gestor vê período e status, mas CID e arquivo ocultos!
    r_gestor = client.get(f"/api/atestados/{atestado_id}", headers=gestor_hdrs)
    assert r_gestor.status_code == 200
    g_data = r_gestor.json()
    assert g_data["sigilo_medico_aplicado"] is True
    assert g_data["cid"] is None
    assert g_data["arquivo_id"] is None
    assert g_data["data_inicio"] == "2026-05-11"
    assert g_data["data_fim"] == "2026-05-13"

    # Gestor tentando baixar anexo médico -> HTTP 403 Forbidden
    r_anexo_gestor = client.get(f"/api/atestados/{atestado_id}/anexo", headers=gestor_hdrs)
    assert r_anexo_gestor.status_code == 403

    # Admin consegue baixar anexo médico + registra auditoria LGPD
    r_anexo_admin = client.get(f"/api/atestados/{atestado_id}/anexo", headers=admin_hdrs)
    assert r_anexo_admin.status_code == 200
    assert r_anexo_admin.content == pdf_bytes

    # FEAT-09: Gestor tentando homologar/decidir atestado médico -> 403 Forbidden (alçada exclusiva do DP/RH)
    r_dec_gestor = client.post(
        f"/api/atestados/{atestado_id}/decidir",
        headers=gestor_hdrs,
        json={"acao": "APROVAR", "justificativa_decisao": "Ciente para escala"},
    )
    assert r_dec_gestor.status_code == 403

    # DP/Admin decide (APROVAR) -> grava AtestadoDecidido no Event Store e aprova ajuste
    r_dec = client.post(
        f"/api/atestados/{atestado_id}/decidir",
        headers=admin_hdrs,
        json={"acao": "APROVAR", "justificativa_decisao": "Homologado pelo DP"},
    )
    assert r_dec.status_code == 200, r_dec.text
    assert r_dec.json()["status"] == "APROVADO"

    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT event_type, version FROM event_store WHERE stream_id = ? ORDER BY version",
        (f"atestado-{atestado_id}",),
    )
    evts2 = [dict(r) for r in c.fetchall()]
    c.execute(
        "SELECT COUNT(*) as total FROM auditoria_lgpd WHERE acao = 'DOWNLOAD_ANEXO_ATESTADO'"
    )
    audit_downloads = c.fetchone()["total"]
    conn.close()
    assert [e["event_type"] for e in evts2] == ["AtestadoSubmetido", "AtestadoDecidido"]
    assert audit_downloads >= 1

    # CalculationEngine via GET /api/tratamento/1/2026-05 deve abonar todos os 3 dias!
    r_esp = client.get("/api/tratamento/1/2026-05", headers=admin_hdrs)
    assert r_esp.status_code == 200, r_esp.text
    dias = {d["data"]: d for d in r_esp.json()["dias"]}
    for dia_iso in ("2026-05-11", "2026-05-12", "2026-05-13"):
        assert any("Falta abonada por Atestado Médico" in inc for inc in dias[dia_iso]["inconsistencias"]), (
            f"Dia {dia_iso} não foi abonado: {dias[dia_iso]}"
        )
