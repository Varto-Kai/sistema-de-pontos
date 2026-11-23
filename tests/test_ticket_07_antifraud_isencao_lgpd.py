import pytest
import sqlite3
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection
from backend.calculation_engine import CalculationEngine

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def admin_headers(client):
    res = client.post("/api/auth/login", json={"email": "admin@tangerino.com.br", "senha": "admin123"})
    assert res.status_code == 200, f"Falha login admin: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def gestor_headers(client):
    res = client.post("/api/auth/login", json={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert res.status_code == 200, f"Falha login gestor: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def colab_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha login colab: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(autouse=True)
def cleanup_test_data():
    yield
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM marcacoes WHERE idempotency_key LIKE '%TESTE_TICKET_07%'")
    c.execute("DELETE FROM ajustes WHERE justificativa LIKE '%TESTE_TICKET_07%'")
    # Restaurar isento_ponto do colaborador 1
    try:
        c.execute("UPDATE colaboradores SET isento_ponto = 0 WHERE id = 1")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("DELETE FROM auditoria_lgpd WHERE detalhes LIKE '%TESTE_TICKET_07%'")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


def test_mock_location_detected_marca_alerta_sem_bloquear(client, colab_headers):
    """
    FR-022 / Cenário 6.1:
    Aplicativo detecta mock location (localização simulada).
    A marcação JAMAIS deve ser rejeitada ou bloqueada (Portaria 671).
    A batida deve ser gravada e conter o alerta 'LOCALIZACAO_SUSPEITA'.
    """
    res = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "mock_location_detected": True,
        "latitude": -23.561414,
        "longitude": -46.655881,
        "idempotency_key": "TESTE_TICKET_07_MOCK_LOC_1"
    }, headers=colab_headers)

    assert res.status_code == 200, f"Marcação não pode ser bloqueada por mock location: {res.text}"
    data = res.json()
    assert data["sucesso"] is True
    assert "alerta_auditoria" in data
    assert "LOCALIZACAO_SUSPEITA" in data["alerta_auditoria"]

    # Verificar no banco de dados
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT alerta_auditoria FROM marcacoes WHERE idempotency_key = ?", ("TESTE_TICKET_07_MOCK_LOC_1",))
    row = c.fetchone()
    conn.close()
    assert row is not None
    assert "LOCALIZACAO_SUSPEITA" in row["alerta_auditoria"]


def test_dispositivo_novo_detectado_sem_bloquear(client, colab_headers):
    """
    FR-022 / Cenário 6.2:
    Colaborador registra por aparelho não previamente vinculado (device_id novo).
    A marcação deve ser gravada normalmente com alerta 'DISPOSITIVO_NOVO'.
    Na batida seguinte do mesmo colaborador com o MESMO aparelho, não deve mais sinalizar DISPOSITIVO_NOVO.
    """
    novo_device = "TEST_DEVICE_PHONE_SN_8899"

    # 1. Primeira batida com dispositivo novo
    res1 = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "device_id": novo_device,
        "idempotency_key": "TESTE_TICKET_07_DEV_1"
    }, headers=colab_headers)

    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["sucesso"] is True
    assert "DISPOSITIVO_NOVO" in (data1.get("alerta_auditoria") or "")

    # 2. Segunda batida com o MESMO dispositivo -> já conhecido para este colaborador
    res2 = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "device_id": novo_device,
        "idempotency_key": "TESTE_TICKET_07_DEV_2"
    }, headers=colab_headers)

    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["sucesso"] is True
    assert "DISPOSITIVO_NOVO" not in (data2.get("alerta_auditoria") or "")


def test_mock_location_e_dispositivo_novo_combinados(client, colab_headers):
    """
    Valida a concatenação harmônica de múltiplos alertas de auditoria (mock location + novo device).
    """
    res = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "mock_location_detected": True,
        "device_id": "TEST_DEVICE_BRAND_NEW_XYZ",
        "idempotency_key": "TESTE_TICKET_07_MOCK_AND_DEV"
    }, headers=colab_headers)

    assert res.status_code == 200
    data = res.json()
    assert "LOCALIZACAO_SUSPEITA" in data["alerta_auditoria"]
    assert "DISPOSITIVO_NOVO" in data["alerta_auditoria"]


def test_web_nao_pode_suprimir_dispositivo_novo_spoofando_coletor_totem(client, colab_headers):
    """
    Anti-spoofing: cliente HTTP em /api/ponto/registrar enviando tipo_coletor='05' com device_id novo
    não possui confiança server-attested e deve continuar recebendo DISPOSITIVO_NOVO.
    """
    res = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "tipo_coletor": "05",
        "device_id": "SPOOFED_KIOSK_DEVICE_999",
        "idempotency_key": "TESTE_TICKET_07_SPOOF_COLETOR_05"
    }, headers=colab_headers)

    assert res.status_code == 200
    data = res.json()
    assert "DISPOSITIVO_NOVO" in (data.get("alerta_auditoria") or "")


def test_colaborador_isento_ponto_art62_nao_grava_gps(client, colab_headers):
    """
    FR-023 / Cenário 6.3:
    Colaborador sem controle de jornada (Art. 62 da CLT / isento_ponto == 1).
    Em respeito à minimização de dados da LGPD:
    - Coordenadas de geolocalização e distância NÃO são coletadas nem gravadas (permanecem None/null).
    - Marcação é gravada normalmente sem falha.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE colaboradores SET isento_ponto = 1 WHERE id = 1")
    conn.commit()
    conn.close()

    res = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "latitude": -23.561414,
        "longitude": -46.655881,
        "idempotency_key": "TESTE_TICKET_07_ISENTO_GPS"
    }, headers=colab_headers)

    assert res.status_code == 200
    data = res.json()
    assert data["sucesso"] is True

    # Comprovante não deve expor GPS coletado
    geo = data["comprovante"]["geolocalizacao"]
    assert geo["latitude"] is None
    assert geo["longitude"] is None
    assert geo["distancia_sede_metros"] is None

    # No banco de dados deve estar nulo
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT latitude, longitude, distancia_sede_metros FROM marcacoes WHERE idempotency_key = ?", ("TESTE_TICKET_07_ISENTO_GPS",))
    row = c.fetchone()
    conn.close()
    assert row["latitude"] is None
    assert row["longitude"] is None
    assert row["distancia_sede_metros"] is None


def test_colaborador_isento_ponto_calculation_engine_sem_apuracao():
    """
    FR-023 / Cenário 6.3:
    Motor de cálculo (CalculationEngine.apurar_dia e apurar_periodo) para colaborador isento (Art. 62):
    - Retorna isento_controle: True
    - Minutos trabalhados, previstos, extras, atrasos e banco zerados
    - Nenhuma ocorrência indevida de falta ou interjornada
    """
    colab_isento = {
        "id": 1,
        "nome": "Victor Isento",
        "cpf": "12345678901",
        "isento_ponto": 1,
        "jornada_diaria_minutos": 480,
        "escala_tipo": "5x2"
    }

    # 1. Apuração diária com batidas
    apurado = CalculationEngine.apurar_dia(
        colaborador=colab_isento,
        data_str="2026-11-04",
        marcacoes_dia=["2026-11-04T08:00:00-03:00", "2026-11-04T18:00:00-03:00"]
    )
    assert apurado["isento_controle"] is True
    assert apurado["total_trabalhado_minutos"] == 0
    assert apurado["total_previsto_minutos"] == 0
    assert apurado["horas_extras_50_minutos"] == 0
    assert apurado["horas_extras_100_minutos"] == 0
    assert apurado["eh_falta"] is False
    assert len(apurado["inconsistencias"]) == 0

    # 2. Apuração de período
    periodo = CalculationEngine.apurar_periodo(
        colaborador=colab_isento,
        data_inicio="2026-11-01",
        data_fim="2026-11-05",
        marcacoes=["2026-11-03T08:00:00-03:00", "2026-11-03T17:00:00-03:00"]
    )
    assert len(periodo) == 5
    for dia in periodo:
        assert dia["isento_controle"] is True
        assert dia["total_previsto_minutos"] == 0
        assert dia["total_trabalhado_minutos"] == 0
        assert dia["eh_falta"] is False


def test_trilha_auditoria_lgpd_exportacoes_fiscais(client, admin_headers):
    """
    FR-025 / Seção 7 LGPD:
    Toda exportação fiscal (AFD ou AEJ) gera registro imutável em auditoria_lgpd.
    """
    # 1. Exportar AFD
    res_afd = client.get("/api/fiscal/afd?data_inicio=2026-11-01&data_fim=2026-11-05", headers=admin_headers)
    assert res_afd.status_code == 200

    # 2. Exportar AEJ
    res_aej = client.get("/api/fiscal/aej?mes_ano=2026-11", headers=admin_headers)
    assert res_aej.status_code == 200

    # 3. Consultar trilha de auditoria LGPD
    res_auditoria = client.get("/api/auditoria/lgpd", headers=admin_headers)
    assert res_auditoria.status_code == 200
    registros = res_auditoria.json()
    assert isinstance(registros, list)

    tipos = [r["tipo_recurso"] for r in registros]
    assert "EXPORTACAO_FISCAL_AFD" in tipos
    assert "EXPORTACAO_FISCAL_AEJ" in tipos


def test_trilha_auditoria_lgpd_leitura_dados_saude_cid(client, colab_headers, admin_headers):
    """
    FR-025 / Seção 7 LGPD:
    Todo acesso/leitura aos detalhes de atestado médico contendo CID gera
    registro de auditoria com tipo_recurso='DADO_SAUDE_CID'.
    """
    # 1. Colaborador cadastra solicitação de atestado médico contendo diagnóstico CID
    res_cad = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-04",
        "tipo_ajuste": "ABONO_ATESTADO",
        "motivo_legal": "CID J06 - Infecção respiratória aguda",
        "justificativa": "TESTE_TICKET_07 Consulta médica e repouso",
        "anexo_nome": "atestado_medico.pdf"
    }, headers=colab_headers)
    assert res_cad.status_code == 200
    ajuste_id = res_cad.json()["ajuste_id"]

    # 2. Leitura dos detalhes do atestado pelo perfil autorizado (Admin)
    res_detalhes = client.get(f"/api/ajustes/{ajuste_id}", headers=admin_headers)
    assert res_detalhes.status_code == 200
    detalhes_ajuste = res_detalhes.json()
    assert "CID J06" in detalhes_ajuste["motivo_legal"]

    # 3. Verificar que a leitura gerou registro na auditoria LGPD
    res_auditoria = client.get("/api/auditoria/lgpd", headers=admin_headers)
    assert res_auditoria.status_code == 200
    registros = res_auditoria.json()

    cids_auditados = [r for r in registros if r["tipo_recurso"] == "DADO_SAUDE_CID"]
    assert len(cids_auditados) > 0
    recursos_ids = [str(r["recurso_id"]) for r in cids_auditados]
    assert str(ajuste_id) in recursos_ids


def test_rbac_consulta_auditoria_lgpd_apenas_admin(client, colab_headers, gestor_headers, admin_headers):
    """
    A consulta à trilha de auditoria LGPD é restrita a administradores.
    Colaborador e Gestor recebem HTTP 403 Forbidden.
    """
    # Colaborador -> 403
    res_colab = client.get("/api/auditoria/lgpd", headers=colab_headers)
    assert res_colab.status_code == 403

    # Gestor -> 403
    res_gestor = client.get("/api/auditoria/lgpd", headers=gestor_headers)
    assert res_gestor.status_code == 403

    # Admin -> 200
    res_admin = client.get("/api/auditoria/lgpd", headers=admin_headers)
    assert res_admin.status_code == 200
