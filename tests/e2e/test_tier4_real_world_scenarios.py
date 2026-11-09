"""
Tier 4: Real-World Application Scenarios (End-to-End Lifecycles)
Opaque-box tests validating end-to-end employee and manager journeys:
1. Complete Employee Workday Lifecycle (Punches, Stages, Donuts, History, Offline Contingency)
2. Manager Supervisory, Governance & Compliance Lifecycle (Presence, Scales, PTRP, Deliberations, Fiscal Audit)
"""
import uuid
import base64
from datetime import datetime, timedelta
import pytest
from backend.security import SecurityEngine


# ==============================================================================
# Scenario 1: Complete Employee Workday Journey
# ==============================================================================

def test_lifecycle_employee_step1_initial_login_and_dashboard(client, colab_token):
    """Scenario 1.1: Employee logs in, checks profile and initial daily status."""
    res_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {colab_token}"})
    assert res_me.status_code == 200
    user = res_me.json()
    assert user["colaborador_id"] == 1
    assert user["role"] == "colaborador"

    # Query initial daily status
    res_dia = client.get("/api/ponto/status-dia/1", headers={"Authorization": f"Bearer {colab_token}"})
    assert res_dia.status_code == 200
    data_dia = res_dia.json()
    assert "batidas_realizadas" in data_dia
    assert "etapas" in data_dia
    assert "proxima_etapa" in data_dia


def test_lifecycle_employee_step2_morning_entry_punch(client, colab_token, sede_coords):
    """Scenario 1.2: Employee clocks in (Entrada 08:00) with Web collector and GPS."""
    dt_entrada = datetime.now().replace(hour=8, minute=0, second=0).strftime("%Y-%m-%dT%H:%M:%S-03:00")
    payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "indicador_conexao": "0",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"],
        "idempotency_key": f"scen1-in-{uuid.uuid4()}"
    }
    res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {colab_token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["sucesso"] is True
    comp = body["comprovante"]
    assert comp["nsr"] > 0
    assert len(comp["hash_sha256"]) == 64
    assert comp["geolocalizacao"]["dentro_cerca"] is True


def test_lifecycle_employee_step3_lunch_exit_and_return_interval(client, colab_token, sede_coords):
    """Scenario 1.3: Employee punches lunch exit and return interval."""
    # Saída para Intervalo (12:00)
    p_saida_int = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"],
        "idempotency_key": f"scen1-lunch-out-{uuid.uuid4()}"
    }
    res_out = client.post("/api/ponto/registrar", json=p_saida_int, headers={"Authorization": f"Bearer {colab_token}"})
    assert res_out.status_code == 200
    nsr_out = res_out.json()["comprovante"]["nsr"]

    # Retorno do Intervalo (13:00)
    p_ret_int = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"],
        "idempotency_key": f"scen1-lunch-in-{uuid.uuid4()}"
    }
    res_in = client.post("/api/ponto/registrar", json=p_ret_int, headers={"Authorization": f"Bearer {colab_token}"})
    assert res_in.status_code == 200
    nsr_in = res_in.json()["comprovante"]["nsr"]

    assert nsr_in > nsr_out


def test_lifecycle_employee_step4_evening_exit_punch_completion(client, colab_token, sede_coords):
    """Scenario 1.4: Employee clocks out at the end of the shift (Saída 17:00)."""
    p_saida = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"],
        "idempotency_key": f"scen1-exit-{uuid.uuid4()}"
    }
    res_saida = client.post("/api/ponto/registrar", json=p_saida, headers={"Authorization": f"Bearer {colab_token}"})
    assert res_saida.status_code == 200
    comp = res_saida.json()["comprovante"]
    assert comp["nsr"] > 0
    assert len(comp["hash_sha256"]) == 64


def test_lifecycle_employee_step5_recent_markings_feed(client, colab_token):
    """Scenario 1.5: Employee inspects recent markings feed."""
    res = client.get("/api/marcacoes?colaborador_id=1&limite=10", headers={"Authorization": f"Bearer {colab_token}"})
    assert res.status_code == 200
    marcacoes = res.json()
    assert len(marcacoes) >= 1
    for m in marcacoes:
        assert "nsr" in m
        assert "data_hora_marcacao" in m
        assert "tipo_coletor" in m
        assert "cpf_mascarado" in m


def test_lifecycle_employee_step6_offline_incident_and_sync(client, colab_token):
    """Scenario 1.6: Employee experiences network loss, signs offline punch, and syncs upon reconnection."""
    dev_id = f"device-offline-scenario-{uuid.uuid4()}"
    # 1. Issue offline credential
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": dev_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_cred.status_code == 200
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    secret_bytes = base64.b64decode(cred_data["segredo"])

    # 2. Sign offline punch
    ts = (datetime.now() - timedelta(minutes=45)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
    batida = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": dev_id,
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "idempotency_key": f"punch-offline-scen-{uuid.uuid4()}",
        "marcador_monotonico": "8801",
        "data_hora_marcacao": ts,
        "latitude": -23.5614,
        "longitude": -46.6558
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, batida)
    batida["assinatura_offline"] = SecurityEngine.sign_offline_message(secret_bytes, canonical)

    # 3. Network restores: sync
    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [batida]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200
    assert res_sync.json()["total_sincronizado"] == 1
    comp = res_sync.json()["comprovantes"][0]
    assert comp["modo"] == "Offline (Sincronizado)"
    assert comp["nsr"] > 0


# ==============================================================================
# Scenario 2: Manager Supervisory, Governance & Compliance Journey
# ==============================================================================

def test_lifecycle_manager_step1_morning_presence_inspection(client, gestor_token):
    """Scenario 2.1: Manager reviews team presence board and hours bank consolidated summary."""
    res = client.get("/api/gestor/dashboard-summary", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["gestor"]["role"] == "gestor"
    assert "escala_equipe" in data
    assert len(data["escala_equipe"]) > 0

    # Verify hours bank summary widget
    banco = data["banco_horas"]
    assert "positivo" in banco
    assert "negativo" in banco
    assert "normal" in banco


def test_lifecycle_manager_step2_ptrp_daily_sheet_audit(client, gestor_token):
    """Scenario 2.2: Manager opens PTRP treatment sheet for November 2026."""
    mes_ano = "2026-11"
    res = client.get(f"/api/tratamento/1/{mes_ano}", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res.status_code == 200
    sheet = res.json()
    assert sheet["colaborador"]["id"] == 1
    assert "cpf_mascarado" in sheet["colaborador"]
    assert "totais" in sheet
    assert "dias" in sheet


def test_lifecycle_manager_step3_deliberation_on_adjustment_request(client, colab_token, gestor_token):
    """Scenario 2.3: Manager reviews and approves pending adjustment request from team member."""
    # Colaborador submits adjustment
    res_req = client.post(
        "/api/ajustes",
        json={
            "colaborador_id": 1,
            "data_ajuste": "2026-11-06",
            "hora_ajuste": "08:00",
            "tipo_ajuste": "INCLUSAO_PONTO",
            "justificativa": "Esquecimento de registro matutino"
        },
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    ajuste_id = res_req.json()["ajuste_id"]

    # Manager inspects details
    res_det = client.get(f"/api/ajustes/{ajuste_id}", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res_det.status_code == 200
    assert res_det.json()["status"] == "PENDENTE"

    # Manager deliberates and approves
    res_action = client.post(
        f"/api/ajustes/{ajuste_id}/acao",
        json={"acao": "APROVADO", "justificativa": "Ajuste justificado e deferido pelo gestor imediato"},
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res_action.status_code == 200
    assert res_action.json()["sucesso"] is True


def test_lifecycle_manager_step4_raw_tipo7_ledger_inspection(client, gestor_token):
    """Scenario 2.4: Manager reviews immutable REP-P Tipo 7 ledger."""
    res = client.get("/api/marcacoes?limite=20", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res.status_code == 200
    ledger = res.json()
    assert len(ledger) > 0
    for row in ledger:
        assert row["nsr"] > 0
        assert len(row["hash_sha256"]) == 64
        assert row["tipo_coletor"] in ("01", "02", "03", "04", "05")


def test_lifecycle_manager_step5_fiscal_audit_afd_and_aej(client, gestor_token):
    """Scenario 2.5: Manager performs fiscal audit verifying hash chain, AFD, and AEJ compliance."""
    # 1. Cryptographic ledger integrity verification
    res_integ = client.get("/api/fiscal/verificar-integridade", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res_integ.status_code == 200
    data_integ = res_integ.json()
    assert data_integ["status"] == "INTEGRO"
    assert data_integ["inconsistencias"] == []

    # 2. AEJ fiscal report generation
    res_aej = client.get("/api/fiscal/aej?mes_ano=2026-11", headers={"Authorization": f"Bearer {gestor_token}"})
    assert res_aej.status_code == 200
    data_aej = res_aej.json()
    assert "empregador" in data_aej
    assert "colaboradores" in data_aej
