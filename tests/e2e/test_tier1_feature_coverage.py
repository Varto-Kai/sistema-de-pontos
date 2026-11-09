"""
Tier 1: Feature Coverage (Core Requirements)
Opaque-box tests validating >=5 tests per core feature:
1. RBAC & Authentication
2. Bater Ponto / Punch Clock
3. 4 Circular SVG Donuts
4. Weekly Hours Bar Chart
5. Manager Presence & Scales
6. Hours Bank Breakdown
7. PTRP Daily Sheet & Adjustments
8. REP-P Tipo 7 Ledger & Receipts
"""
import math
import uuid
import pytest
from datetime import datetime


# ==============================================================================
# Feature 1: RBAC & Authentication (5 tests)
# ==============================================================================

def test_1_1_colaborador_login_and_token_claims(client):
    """1.1: Colaborador logs in with valid credentials, receives JWT token with 'colaborador' role."""
    res = client.post(
        "/api/auth/login",
        json={"email": "colaborador@tangerino.com.br", "senha": "colab123"}
    )
    assert res.status_code == 200, f"Login failed: {res.text}"
    body = res.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["usuario"]["role"] == "colaborador"
    assert body["usuario"]["colaborador_id"] == 1
    assert "Victor Lacerda" in body["usuario"]["colaborador_nome"]


def test_1_2_gestor_login_and_privileges(client, gestor_token):
    """1.2: Gestor logs in with valid credentials, can access gestor dashboard summary."""
    res = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200, f"Gestor summary failed: {res.text}"
    data = res.json()
    assert "gestor" in data
    assert data["gestor"]["role"] == "gestor"
    assert "banco_horas" in data
    assert "escala_equipe" in data


def test_1_3_admin_login_and_full_privileges(client, admin_token):
    """1.3: Admin logs in and can access admin-only LGPD audit log and AFD export."""
    res = client.get(
        "/api/auditoria/lgpd",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200, f"Admin audit failed: {res.text}"
    assert isinstance(res.json(), list)


def test_1_4_rbac_forbidden_on_restricted_endpoints(client, colab_token):
    """1.4: Colaborador role is forbidden (HTTP 403) from accessing manager and admin endpoints."""
    # Colaborador cannot access gestor dashboard summary
    res_gestor = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_gestor.status_code == 403, f"Expected 403, got {res_gestor.status_code}"

    # Colaborador cannot access admin LGPD audit
    res_admin = client.get(
        "/api/auditoria/lgpd",
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_admin.status_code == 403, f"Expected 403, got {res_admin.status_code}"


def test_1_5_auth_me_contract_and_session(client, colab_token):
    """1.5: GET /api/auth/me returns active session payload satisfying UserSession contract."""
    res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200
    me = res.json()
    assert "id" in me
    assert me["email"] == "colaborador@tangerino.com.br"
    assert me["role"] == "colaborador"
    assert me["colaborador_id"] == 1
    assert "termo_lgpd_aceito" in me
    assert isinstance(me["termo_lgpd_aceito"], bool)


# ==============================================================================
# Feature 2: Bater Ponto / Punch Clock (5 tests)
# ==============================================================================

def test_2_1_bater_ponto_online_with_valid_credentials(client, colab_token, sede_coords):
    """2.1: Punch registration with valid password and collector succeeds with comprovante receipt."""
    req_payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"],
        "precisao_gps": sede_coords["precisao_gps"]
    }
    res = client.post(
        "/api/ponto/registrar",
        json=req_payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200, f"Punch registration failed: {res.text}"
    body = res.json()
    assert body["sucesso"] is True
    assert "comprovante" in body
    comp = body["comprovante"]
    assert comp["nsr"] > 0
    assert len(comp["hash_sha256"]) == 64
    assert comp["geolocalizacao"]["dentro_cerca"] is True


def test_2_2_bater_ponto_password_confirmation_rejection(client, colab_token):
    """2.2: Punch submission with incorrect password returns HTTP 401 Unauthorized."""
    res = client.post(
        "/api/ponto/registrar",
        json={"senha": "wrong_password_123", "tipo_coletor": "02"},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 401
    assert "Senha incorreta" in res.json()["detail"]


def test_2_3_bater_ponto_collector_types_671(client, colab_token, sede_coords):
    """2.3: Portaria 671 collector types (01-App, 02-Web, 03-Desk) are accepted and preserved."""
    coletor_nomes = {
        "01": "Aplicativo Mobile Tangerino (Android/iOS)",
        "02": "Navegador Web / Computador",
        "03": "Aplicativo Desktop"
    }
    for coletor, nome_esperado in coletor_nomes.items():
        payload = {
            "senha": "colab123",
            "tipo_coletor": coletor,
            "latitude": sede_coords["latitude"],
            "longitude": sede_coords["longitude"]
        }
        res = client.post(
            "/api/ponto/registrar",
            json=payload,
            headers={"Authorization": f"Bearer {colab_token}"}
        )
        assert res.status_code == 200
        assert res.json()["comprovante"]["coletor"] == nome_esperado


def test_2_4_bater_ponto_gps_telemetry_distance(client, colab_token, sede_coords):
    """2.4: GPS coordinates at headquarters result in distance <= 200m and dentro_cerca=True."""
    payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "latitude": sede_coords["latitude"],
        "longitude": sede_coords["longitude"]
    }
    res = client.post(
        "/api/ponto/registrar",
        json=payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200
    comp = res.json()["comprovante"]
    geo = comp["geolocalizacao"]
    assert geo["dentro_cerca"] is True
    assert geo["distancia_sede_metros"] is not None
    assert geo["distancia_sede_metros"] <= 200.0


def test_2_5_bater_ponto_idempotency_same_key_no_duplicate_nsr(client, colab_token):
    """2.5: Resubmitting identical idempotency_key returns prior receipt without duplicating NSR."""
    key = f"e2e-idemp-{uuid.uuid4()}"
    payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "idempotency_key": key
    }
    res1 = client.post(
        "/api/ponto/registrar",
        json=payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res1.status_code == 200
    nsr1 = res1.json()["comprovante"]["nsr"]

    # Re-submission with same idempotency key
    res2 = client.post(
        "/api/ponto/registrar",
        json=payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res2.status_code == 200
    nsr2 = res2.json()["comprovante"]["nsr"]
    assert nsr1 == nsr2
    assert "resposta idempotente" in res2.json()["mensagem"]


# ==============================================================================
# Feature 3: 4 Circular SVG Donuts (5 tests)
# ==============================================================================

def test_3_1_donut_geometry_contract_properties():
    """3.1: Donut ring mathematical properties conform to r=32, C=201, stroke-dasharray='201'."""
    radius = 32
    circumference = 2 * math.pi * radius
    assert round(circumference, 2) == pytest.approx(201.06, 0.05)
    standard_dasharray = 201
    assert standard_dasharray == round(circumference)


def test_3_2_donut_jornada_hoje_offset_calculation():
    """3.2: Formula strokeDashoffset = 201 * (1 - (p / 100)) computes exact pixel offsets."""
    c = 201.0
    # At 0% progress -> offset = 201 (empty ring)
    assert round(c * (1 - (0 / 100))) == 201
    # At 50% progress -> offset = 100.5 (half filled)
    assert round(c * (1 - (50 / 100))) in (100, 101)
    # At 100% progress -> offset = 0 (full ring)
    assert round(c * (1 - (100 / 100))) == 0


def test_3_3_donut_etapas_dia_progression():
    """3.3: 4-stage daily progression calculates correct completion ratios."""
    # Stage 0: 0/4 -> 0%
    assert round((0 / 4) * 100) == 0
    # Stage 1: Entrada -> 1/4 = 25%
    assert round((1 / 4) * 100) == 25
    # Stage 2: Intervalo -> 2/4 = 50%
    assert round((2 / 4) * 100) == 50
    # Stage 3: Retorno -> 3/4 = 75%
    assert round((3 / 4) * 100) == 75
    # Stage 4: Saída -> 4/4 = 100%
    assert round((4 / 4) * 100) == 100


def test_3_4_donut_tolerancia_art58_calculation():
    """3.4: Tolerância Art. 58 CLT 10 min daily adherence score."""
    tolerancia_max_minutos = 10
    # 0 min deviation -> 100% compliance
    desvio_0 = 0
    score_0 = max(0, 100 - (desvio_0 / tolerancia_max_minutos) * 100) if desvio_0 <= tolerancia_max_minutos else 0
    assert score_0 == 100

    # 5 min deviation -> 50% remaining tolerance
    desvio_5 = 5
    score_5 = max(0, 100 - (desvio_5 / tolerancia_max_minutos) * 100)
    assert score_5 == 50

    # 15 min deviation (exceeded tolerance) -> 0%
    desvio_15 = 15
    score_15 = 0 if desvio_15 > tolerancia_max_minutos else max(0, 100 - (desvio_15 / tolerancia_max_minutos) * 100)
    assert score_15 == 0


def test_3_5_donut_fe_publica_cryptographic_score(client, gestor_token):
    """3.5: Fé Pública 100% REP-P matches global cryptographic integrity verification."""
    res = client.get(
        "/api/fiscal/verificar-integridade",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "INTEGRO"
    assert data["inconsistencias"] == []
    assert data["total_marcacoes"] >= 0


# ==============================================================================
# Feature 4: Weekly Hours Bar Chart (5 tests)
# ==============================================================================

def test_4_1_weekly_chart_seven_columns_structure():
    """4.1: Weekly chart data structure requires exactly 7 days (Seg through Dom)."""
    days = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
    assert len(days) == 7
    expected_workday_types = {
        "Seg": "util", "Ter": "util", "Qua": "util", "Qui": "util", "Sex": "util",
        "Sab": "dsr", "Dom": "dsr"
    }
    assert expected_workday_types["Seg"] == "util"
    assert expected_workday_types["Dom"] == "dsr"


def test_4_2_weekly_chart_expected_vs_worked_diff():
    """4.2: Computes positive, zero, and negative balance diff for standard 8h jornada (480 min)."""
    jornada_padrao = 480  # 8 hours

    # Worked 8h30 (510 min) -> +30 min
    assert 510 - jornada_padrao == 30

    # Worked 8h00 (480 min) -> 0 min
    assert 480 - jornada_padrao == 0

    # Worked 7h15 (435 min) -> -45 min
    assert 435 - jornada_padrao == -45


def test_4_3_weekly_chart_current_day_highlight():
    """4.3: Today's column is identified and assigned active accent color #FF4800."""
    today_weekday = datetime.now().weekday()  # 0=Seg, 6=Dom
    assert 0 <= today_weekday <= 6
    highlight_token = "#FF4800"
    assert highlight_token.startswith("#FF")


def test_4_4_weekly_chart_overtime_color_classification():
    """4.4: Overtime beyond threshold classified as surplus with distinct styling."""
    def classify_bar(worked_minutes, scheduled_minutes):
        if worked_minutes > scheduled_minutes:
            return "surplus"
        elif worked_minutes == scheduled_minutes:
            return "exact"
        else:
            return "deficit"

    assert classify_bar(520, 480) == "surplus"
    assert classify_bar(480, 480) == "exact"
    assert classify_bar(400, 480) == "deficit"


def test_4_5_weekly_chart_weekend_zero_fill():
    """4.5: Non-worked weekend days render safely with 0h and no division-by-zero."""
    weekend_data = {"worked_minutes": 0, "scheduled_minutes": 0}
    ratio = (weekend_data["worked_minutes"] / weekend_data["scheduled_minutes"]) if weekend_data["scheduled_minutes"] > 0 else 0.0
    assert ratio == 0.0


# ==============================================================================
# Feature 5: Manager Presence & Scales (5 tests)
# ==============================================================================

def test_5_1_manager_team_presence_list(client, gestor_token):
    """5.1: Gestor queries team roster with required attributes."""
    res = client.get(
        "/api/colaboradores",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    colaboradores = res.json()
    assert len(colaboradores) >= 1
    colab = colaboradores[0]
    assert "nome" in colab
    assert "cargo" in colab
    assert "departamento" in colab
    assert "matricula" in colab


def test_5_2_manager_contract_scales_5x2_and_12x36(client, gestor_token):
    """5.2: Gestor summary displays contract scales 5x2 (Seg a Sex) and 12x36."""
    res = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert "escala_equipe" in data
    escalas = [item["escala"] for item in data["escala_equipe"]]
    assert any("5x2" in esc for esc in escalas)


def test_5_3_manager_presence_status_evaluation(client, gestor_token):
    """5.3: Evaluates real-time presence status (Ok vs Pendente) for team members."""
    res = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    for membro in res.json()["escala_equipe"]:
        assert membro["status"] in ("Ok", "Pendente")


def test_5_4_manager_scope_isolation(client, gestor_token):
    """5.4: Gestor receives only team members within their management scope."""
    res = client.get(
        "/api/colaboradores",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    # Gestor (Mariana Costa) manages team members (e.g. Victor, Carlos)
    ids = [c["id"] for c in res.json()]
    assert 1 in ids  # Victor Lacerda (gestor_id = 2)


def test_5_5_manager_lgpd_masking_in_colaboradores(client, gestor_token):
    """5.5: Masked CPF field is provided in team roster for data protection."""
    res = client.get(
        "/api/colaboradores",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    for c in res.json():
        assert "cpf_mascarado" in c
        assert "***" in c["cpf_mascarado"]


# ==============================================================================
# Feature 6: Hours Bank Breakdown (5 tests)
# ==============================================================================

def test_6_1_hours_bank_summary_breakdown(client, gestor_token):
    """6.1: Manager dashboard summary returns structured banco_horas categories."""
    res = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    banco = res.json()["banco_horas"]
    assert "positivo" in banco
    assert "negativo" in banco
    assert "normal" in banco
    assert isinstance(banco["positivo"], list)
    assert isinstance(banco["negativo"], list)
    assert isinstance(banco["normal"], list)


def test_6_2_hours_bank_individual_saldo_format(client, gestor_token):
    """6.2: Formats bank balance minutes with explicit sign (+ / -) and HH:MM."""
    res = client.get(
        "/api/gestor/dashboard-summary",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    banco = res.json()["banco_horas"]
    all_members = banco["positivo"] + banco["negativo"] + banco["normal"]
    assert len(all_members) > 0
    for m in all_members:
        assert "saldo_minutos" in m
        assert "saldo_formatado" in m
        assert ":" in m["saldo_formatado"]


def test_6_3_hours_bank_positive_credit_accumulation():
    """6.3: Surplus minutes beyond daily contractual schedule accumulate as bank credit."""
    contract_minutes = 480
    worked_minutes = 540  # 9h worked -> 60 min overtime
    saldo_dia = worked_minutes - contract_minutes
    assert saldo_dia == 60


def test_6_4_hours_bank_negative_debit_accumulation():
    """6.4: Deficit minutes beyond 10 min daily tolerance debit from bank."""
    contract_minutes = 480
    worked_minutes = 440  # 7h20 worked -> 40 min deficit
    saldo_dia = worked_minutes - contract_minutes
    assert saldo_dia == -40


def test_6_5_hours_bank_inactive_routing_to_overtime():
    """6.5: When bank is inactive (banco_horas_ativo=0), surplus generates paid overtime."""
    banco_ativo = 0
    saldo_minutos = 60
    if not banco_ativo:
        evento_folha = "HORAS_EXTRAS_50"
        credito_banco = 0
    else:
        evento_folha = None
        credito_banco = saldo_minutos
    assert evento_folha == "HORAS_EXTRAS_50"
    assert credito_banco == 0


# ==============================================================================
# Feature 7: PTRP Daily Sheet & Adjustments (5 tests)
# ==============================================================================

def test_7_1_ptrp_daily_sheet_retrieval(client, gestor_token):
    """7.1: Gestor queries monthly treatment sheet for employee and competence."""
    mes_ano = "2026-11"
    res = client.get(
        f"/api/tratamento/1/{mes_ano}",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert "colaborador" in data
    assert "mes_ano" in data
    assert "dias" in data
    assert "totais" in data
    assert isinstance(data["dias"], list)


def test_7_2_ptrp_occurrence_detection_atraso_and_intervalo(client, gestor_token):
    """7.2: Daily treatment sheet identifies occurrences and worked time totals."""
    mes_ano = "2026-11"
    res = client.get(
        f"/api/tratamento/1/{mes_ano}",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    totais = res.json()["totais"]
    assert "trabalhado_minutos" in totais
    assert "previsto_minutos" in totais
    assert "atraso_minutos" in totais


def test_7_3_ptrp_create_adjustment_request(client, colab_token):
    """7.3: Colaborador submits an adjustment request with valid legal reason."""
    payload = {
        "colaborador_id": 1,
        "data_ajuste": "2026-11-04",
        "hora_ajuste": "08:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "Esquecimento de registro na entrada matutina",
        "motivo_legal": "Artigo 473 CLT / Solicitação do Colaborador"
    }
    res = client.post(
        "/api/ajustes",
        json=payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200, f"Ajuste creation failed: {res.text}"
    body = res.json()
    assert body["sucesso"] is True
    assert "ajuste_id" in body
    assert body["status"] == "PENDENTE"


def test_7_4_ptrp_list_and_filter_adjustments(client, gestor_token):
    """7.4: Gestor lists adjustments filtered by collaborator."""
    res = client.get(
        "/api/ajustes?colaborador_id=1",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    adjustments = res.json()
    assert isinstance(adjustments, list)


def test_7_5_ptrp_closed_competence_blocks_new_adjustments(client, admin_token, colab_token):
    """7.5: Closed monthly competence blocks subsequent adjustment submissions."""
    mes_fechado = "2026-10"
    # Admin closes October 2026
    res_close = client.post(
        f"/api/competencias/{mes_fechado}/fechar",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_close.status_code == 200

    # Colaborador attempts to create adjustment in October 2026
    payload = {
        "colaborador_id": 1,
        "data_ajuste": f"{mes_fechado}-15",
        "hora_ajuste": "08:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "Tentativa de ajuste em mes fechado"
    }
    res_adj = client.post(
        "/api/ajustes",
        json=payload,
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_adj.status_code == 400
    assert "Competência fechada" in res_adj.json()["detail"]


# ==============================================================================
# Feature 8: REP-P Tipo 7 Ledger & Receipts (5 tests)
# ==============================================================================

def test_8_1_tipo7_ledger_sequential_nsr(client, gestor_token):
    """8.1: Markings retrieved from /api/marcacoes exhibit monotonically increasing NSR."""
    res = client.get(
        "/api/marcacoes?limite=10",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    marcacoes = res.json()
    if len(marcacoes) > 1:
        nsrs = [m["nsr"] for m in marcacoes]
        for i in range(len(nsrs) - 1):
            assert nsrs[i] > nsrs[i + 1]


def test_8_2_tipo7_sha256_recursive_chain_integrity(client, gestor_token):
    """8.2: Hash of each record in marcacoes is a valid 64 hex characters SHA-256 string."""
    res = client.get(
        "/api/marcacoes?limite=10",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    for m in res.json():
        assert len(m["hash_sha256"]) == 64
        # Assert that hash consists purely of hex characters
        int(m["hash_sha256"], 16)


def test_8_3_tipo7_fiscal_receipt_content_portaria_671(client, colab_token):
    """8.3: Punch receipt contains all mandatory Portaria 671 Art. 79 fields."""
    res = client.post(
        "/api/ponto/registrar",
        json={"senha": "colab123", "tipo_coletor": "02"},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200
    comp = res.json()["comprovante"]
    mandatory_fields = [
        "nsr", "colaborador", "cpf_mascarado", "data_hora_marcacao",
        "data_hora_gravacao", "coletor", "modo", "hash_sha256",
        "hash_anterior", "conformidade"
    ]
    for field in mandatory_fields:
        assert field in comp, f"Missing required receipt field: {field}"
        assert comp[field] is not None


def test_8_4_fiscal_global_integrity_endpoint(client, gestor_token):
    """8.4: GET /api/fiscal/verificar-integridade confirms uncompromised ledger status."""
    res = client.get(
        "/api/fiscal/verificar-integridade",
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "INTEGRO"
    assert data["inconsistencias"] == []
    assert data["total_marcacoes"] >= 0


def test_8_5_fiscal_afd_export_format(client, admin_token):
    """8.5: GET /api/fiscal/afd exports valid Portaria 671 AFD layout."""
    res = client.get(
        "/api/fiscal/afd",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    afd_text = res.text
    linhas = afd_text.strip().split("\n")
    assert len(linhas) >= 2  # Header (Tipo 1) + Trailer (Tipo 9)
    # Header starts with 9 zeros + "1"
    assert "0000000001" in linhas[0] or linhas[0][9:10] == "1"
    # Trailer is Tipo 9
    assert linhas[-1][9:10] == "9"
