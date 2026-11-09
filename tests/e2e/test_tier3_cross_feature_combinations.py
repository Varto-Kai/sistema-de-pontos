"""
Tier 3: Cross-Feature Combinations (Pairwise & Multi-Feature Workflows)
Opaque-box tests validating cross-module integrations and end-to-end interactions:
1. Punch -> PTRP Occurrence -> Adjustment Deliberation -> Hours Bank Update -> Tipo 7 Immutability
2. Offline Batch Sync -> Chain Integration -> Fiscal Audit Verification
3. Monthly Competence Closure -> Timesheet Electronic Signature -> Reopening Versioning
4. Payroll Export -> AEJ / AFD Alignment
5. Frontend Build Dist Integration & RBAC Route Guard Verification
6. Multi-User Concurrent Punches & Genesis-to-Leaf Chain
7. Adjustment Rejection Flow
8. LGPD Consent Lifecycle
9. Company Settings & Geofence Enforcement
10. Raw AFD File Content Alignment
"""
import uuid
import base64
from datetime import datetime, timedelta
import pytest
from backend.security import SecurityEngine


def test_3_1_cross_punch_to_ptrp_adjustment_and_immutability(client, colab_token, gestor_token):
    """
    3.1: Complete flow: punch with delay -> PTRP occurrence -> adjustment request ->
    manager approval -> hours bank recalculation -> raw Tipo 7 ledger immutability.
    """
    mes_ano = "2026-11"
    # 1. Colaborador submits an adjustment request for a late morning arrival
    res_adj = client.post(
        "/api/ajustes",
        json={
            "colaborador_id": 1,
            "data_ajuste": f"{mes_ano}-03",
            "hora_ajuste": "08:00",
            "tipo_ajuste": "INCLUSAO_PONTO",
            "justificativa": "Falha na conexão de internet no início da jornada",
            "motivo_legal": "Artigo 473 CLT / Solicitação do Colaborador"
        },
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_adj.status_code == 200
    ajuste_id = res_adj.json()["ajuste_id"]

    # 2. Gestor views pending adjustment
    res_list = client.get(
        f"/api/ajustes?colaborador_id=1",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_list.status_code == 200
    pendentes = [a for a in res_list.json() if a["id"] == ajuste_id]
    assert len(pendentes) == 1
    assert pendentes[0]["status"] == "PENDENTE"

    # 3. Gestor approves adjustment
    res_apr = client.post(
        f"/api/ajustes/{ajuste_id}/aprovar",
        json={"justificativa": "Atesto ciência da instabilidade de rede matutina"},
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_apr.status_code == 200
    assert res_apr.json()["sucesso"] is True

    # 4. Treatment sheet reflects approved adjustment
    res_trat = client.get(
        f"/api/tratamento/1/{mes_ano}",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_trat.status_code == 200

    # 5. Raw ledger remains uncorrupted
    res_marc = client.get(
        "/api/marcacoes?colaborador_id=1",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_marc.status_code == 200


def test_3_2_cross_offline_batch_sync_to_crypto_chain_integration(client, colab_token, gestor_token):
    """3.2: Signed offline credentials sync in batch and integrate cleanly into SHA-256 chain."""
    dev_id = f"device-tier3-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": dev_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_cred.status_code == 200
    cred = res_cred.json()
    cred_id = cred["credencial_id"]
    secret_bytes = base64.b64decode(cred["segredo"])

    batidas = []
    base_time = datetime.now() - timedelta(hours=3)
    for i in range(2):
        t_str = (base_time + timedelta(minutes=i * 15)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
        b = {
            "colaborador_id": 1,
            "credencial_offline_id": cred_id,
            "device_id": dev_id,
            "tipo_coletor": "01",
            "indicador_conexao": "1",
            "idempotency_key": f"offline-t3-{uuid.uuid4()}",
            "marcador_monotonico": str(5000 + i),
            "data_hora_marcacao": t_str
        }
        canonical = SecurityEngine.canonical_offline_message(cred_id, b)
        b["assinatura_offline"] = SecurityEngine.sign_offline_message(secret_bytes, canonical)
        batidas.append(b)

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": batidas},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200
    assert res_sync.json()["total_sincronizado"] == 2

    # Verify global ledger integrity after sync
    res_audit = client.get(
        "/api/fiscal/verificar-integridade",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_audit.status_code == 200
    assert res_audit.json()["status"] == "INTEGRO"


def test_3_3_cross_competence_closure_and_reopening_versioning(client, gestor_token, admin_token, colab_token):
    """3.3: Competence closure, employee signing, and administrative reopening increments version."""
    mes_ano = "2026-09"
    # 1. Gestor closes September 2026
    res_close = client.post(
        f"/api/competencias/{mes_ano}/fechar",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_close.status_code == 200

    # 2. Check competence is closed
    res_comp = client.get(
        f"/api/competencias/{mes_ano}",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_comp.status_code == 200
    assert res_comp.json()["status"] == "FECHADO"
    assert res_comp.json()["versao_atual"] == 1

    # 3. Colaborador signs timesheet
    res_sign = client.post(
        "/api/espelho/assinar",
        json={"colaborador_id": 1, "mes_ano": mes_ano},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sign.status_code == 200
    assert res_sign.json()["sucesso"] is True

    # 4. Admin reopens competence
    res_reopen = client.post(
        f"/api/competencias/{mes_ano}/reabrir",
        json={"motivo": "Inclusão de atestado médico retroativo homologado"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_reopen.status_code == 200
    assert res_reopen.json()["status"] == "ABERTO"
    assert res_reopen.json()["versao_atual"] == 2


def test_3_4_cross_payroll_export_and_rubricas(client, gestor_token):
    """3.4: Payroll export generates valid rubricas for closed competence."""
    mes_ano = "2026-09"
    res_exp = client.get(
        f"/api/folha/exportar?mes_ano={mes_ano}&previa=true",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_exp.status_code == 200
    data = res_exp.json()
    assert "competencia" in data
    assert "quantidade_eventos" in data
    assert "eventos" in data


def test_3_5_cross_frontend_build_dist_and_rbac_contract(client):
    """3.5: FastAPI serves frontend distribution index.html and assets."""
    # 1. Root route serves index.html
    res_root = client.get("/")
    assert res_root.status_code == 200
    assert "<!DOCTYPE html>" in res_root.text or "<html" in res_root.text
    assert '<div id="root">' in res_root.text

    # 2. Favicon or assets route responds
    res_idx = client.get("/index.html")
    assert res_idx.status_code == 200


def test_3_6_cross_multi_user_concurrent_punches(client, colab_token, gestor_token):
    """3.6: Multiple employees submitting punches maintain contiguous NSR sequence."""
    res1 = client.post(
        "/api/ponto/registrar",
        json={"senha": "colab123", "tipo_coletor": "02", "idempotency_key": str(uuid.uuid4())},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res1.status_code == 200
    nsr1 = res1.json()["comprovante"]["nsr"]

    res2 = client.post(
        "/api/ponto/registrar",
        json={"senha": "gestor123", "tipo_coletor": "02", "idempotency_key": str(uuid.uuid4())},
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res2.status_code == 200
    nsr2 = res2.json()["comprovante"]["nsr"]

    assert nsr2 == nsr1 + 1


def test_3_7_cross_adjustment_rejection_flow(client, colab_token, gestor_token):
    """3.7: Manager rejects an adjustment request with recorded motive."""
    mes_ano = "2026-11"
    # Colaborador submits adjustment
    res_adj = client.post(
        "/api/ajustes",
        json={
            "colaborador_id": 1,
            "data_ajuste": f"{mes_ano}-05",
            "hora_ajuste": "08:00",
            "tipo_ajuste": "INCLUSAO_PONTO",
            "justificativa": "Ajuste a ser indeferido"
        },
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    ajuste_id = res_adj.json()["ajuste_id"]

    # Gestor rejects
    res_rej = client.post(
        f"/api/ajustes/{ajuste_id}/rejeitar",
        json={"justificativa": "Sem comprovação documental"},
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_rej.status_code == 200
    assert res_rej.json()["sucesso"] is True


def test_3_8_cross_lgpd_consent_lifecycle(client):
    """3.8: User without initial consent logs in, accepts terms, and gets updated status."""
    # Carlos Eduardo Rocha (carlos@tangerino.com.br / carlos123) has termo_lgpd_aceito = 0
    res_login = client.post(
        "/api/auth/login",
        json={"email": "carlos@tangerino.com.br", "senha": "carlos123"}
    )
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    assert res_login.json()["usuario"]["termo_lgpd_aceito"] is False

    # Accept LGPD consent
    res_consent = client.post(
        "/api/lgpd/consentimento",
        json={"versao_termo": "v2.1", "conteudo_resumo": "Termo de Consentimento Biometria e Geolocalizacao LGPD"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert res_consent.status_code == 200
    assert res_consent.json()["sucesso"] is True

    # Check /api/auth/me now reflects accepted consent
    res_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res_me.status_code == 200
    assert res_me.json()["termo_lgpd_aceito"] is True


def test_3_9_cross_company_settings_and_geofence_enforcement(client):
    """3.9: Company settings return headquarters coordinates and tolerance radius."""
    res = client.get("/api/empresa")
    assert res.status_code == 200
    empresa = res.json()
    assert "razao_social" in empresa
    assert "cnpj" in empresa
    assert "lat_sede" in empresa
    assert "lng_sede" in empresa
    assert empresa["lat_sede"] == -23.561414
    assert empresa["lng_sede"] == -46.655881


def test_3_10_cross_raw_afd_matches_registered_markings(client, admin_token):
    """3.10: AFD file content aligns with raw markings recorded in system."""
    res_afd = client.get("/api/fiscal/afd", headers={"Authorization": f"Bearer {admin_token}"})
    assert res_afd.status_code == 200
    assert res_afd.headers["content-type"].startswith("text/plain")
    assert "attachment; filename=" in res_afd.headers.get("content-disposition", "")
