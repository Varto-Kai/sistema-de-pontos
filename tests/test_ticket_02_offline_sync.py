import uuid
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha no login: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_offline_sync_preserves_original_timestamp_and_monotonic_marker(client, auth_headers):
    """
    Cenário 2.1 e 2.2 / FR-008:
    Uma marcação offline sincronizada preserva integralmente a data/hora original capturada
    pelo dispositivo, grava o marcador monotônico e indicador_conexao='1'.
    """
    orig_ts = "2026-11-04T08:15:30-03:00"
    monotonico = "1730718930000"
    idemp = f"offline-preserve-ts-{uuid.uuid4()}"

    payload = {
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": orig_ts,
                "marcador_monotonico": monotonico,
                "idempotency_key": idemp,
                "latitude": -23.5614,
                "longitude": -46.6558
            }
        ]
    }

    res = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res.status_code == 200, f"Falha na sincronização: {res.text}"
    data = res.json()
    assert data["sucesso"] is True
    assert len(data["comprovantes"]) == 1

    comp = data["comprovantes"][0]
    assert comp["data_hora_marcacao"] == orig_ts
    assert comp["marcador_monotonico"] == monotonico
    assert comp["modo"] == "Offline (Sincronizado)"
    nsr = comp["nsr"]

    # Verificar no banco de dados se foi persistido corretamente
    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT * FROM marcacoes WHERE nsr = :nsr"),
            {"nsr": nsr},
        ).mappings().first()

    assert row is not None
    assert row["data_hora_marcacao"] == orig_ts
    assert row["indicador_conexao"] == "1"
    assert row["marcador_monotonico"] == monotonico
    assert row["idempotency_key"] == idemp

def test_offline_batch_synchronization_in_order_with_consecutive_nsrs_and_hash_chain(client, auth_headers):
    """
    Cenário 2.2 / FR-002, FR-003:
    Sincronização em lote de múltiplas batidas offline. Atribui NSR consecutivo
    na ordem de gravação e mantém a integridade do hash encadeado SHA-256.
    """
    u = uuid.uuid4().hex[:8]
    payload = {
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": "2026-11-04T08:00:00-03:00",
                "marcador_monotonico": "1001",
                "idempotency_key": f"batch-{u}-01"
            },
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": "2026-11-04T12:00:00-03:00",
                "marcador_monotonico": "1002",
                "idempotency_key": f"batch-{u}-02"
            },
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": "2026-11-04T13:00:00-03:00",
                "marcador_monotonico": "1003",
                "idempotency_key": f"batch-{u}-03"
            }
        ]
    }

    res = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res.status_code == 200, f"Falha na sincronização em lote: {res.text}"
    data = res.json()
    assert data["sucesso"] is True
    assert len(data["comprovantes"]) == 3

    comp1 = data["comprovantes"][0]
    comp2 = data["comprovantes"][1]
    comp3 = data["comprovantes"][2]

    # NSRs devem ser estritamente consecutivos
    assert comp2["nsr"] == comp1["nsr"] + 1
    assert comp3["nsr"] == comp2["nsr"] + 1

    # Verificar integridade do hash encadeado no banco de dados
    from sqlalchemy import bindparam, text
    stmt = text("SELECT nsr, hash_sha256, hash_anterior FROM marcacoes WHERE nsr IN :nsrs ORDER BY nsr ASC").bindparams(
        bindparam("nsrs", expanding=True)
    )
    with get_connection() as conn:
        rows = conn.execute(stmt, {"nsrs": [comp1["nsr"], comp2["nsr"], comp3["nsr"]]}).mappings().all()

    assert len(rows) == 3
    # O hash anterior do 2º registro deve ser o hash_sha256 do 1º registro
    assert rows[1]["hash_anterior"] == rows[0]["hash_sha256"]
    # O hash anterior do 3º registro deve ser o hash_sha256 do 2º registro
    assert rows[2]["hash_anterior"] == rows[1]["hash_sha256"]

def test_clock_drift_detection_flags_audit_alert_when_exceeding_threshold(client, auth_headers):
    """
    Cenário 2.3 / FR-010:
    Quando o relógio do dispositivo difere do servidor em mais de 5 minutos,
    a batida NÃO é descartada, mas recebe o alerta 'DESVIO_RELOGIO_DETECTADO' com o desvio em minutos.
    """
    now = datetime.now()
    # Desvio de 45 minutos no passado
    drift_ts = (now - timedelta(minutes=45)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
    idemp = f"drift-exceeded-{uuid.uuid4()}"

    payload = {
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": drift_ts,
                "marcador_monotonico": "5001",
                "idempotency_key": idemp
            }
        ]
    }

    res = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res.status_code == 200, f"Erro: {res.text}"
    data = res.json()
    assert data["sucesso"] is True
    resultado = data["resultados"][0]

    # Deve conter alerta de desvio de relógio
    assert resultado["alerta_auditoria"] is not None
    assert "DESVIO_RELOGIO_DETECTADO" in resultado["alerta_auditoria"]
    assert "min" in resultado["alerta_auditoria"]

    # Verificar persistência no banco
    nsr = resultado["comprovante"]["nsr"]
    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT alerta_auditoria FROM marcacoes WHERE nsr = :nsr"),
            {"nsr": nsr},
        ).mappings().first()

    assert row["alerta_auditoria"] is not None
    assert "DESVIO_RELOGIO_DETECTADO" in row["alerta_auditoria"]

def test_no_clock_drift_alert_when_within_five_minutes(client, auth_headers):
    """
    Cenário 2.3:
    Desvio dentro da tolerância de 5 minutos (ex: 2 minutos) não gera alerta de desvio de relógio.
    """
    now = datetime.now()
    normal_ts = (now - timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
    idemp = f"drift-within-tolerance-{uuid.uuid4()}"

    payload = {
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": normal_ts,
                "marcador_monotonico": "6001",
                "idempotency_key": idemp
            }
        ]
    }

    res = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res.status_code == 200, f"Erro: {res.text}"
    data = res.json()
    resultado = data["resultados"][0]

    alerta = resultado.get("alerta_auditoria")
    if alerta:
        assert "DESVIO_RELOGIO_DETECTADO" not in alerta

def test_offline_sync_idempotency_does_not_duplicate_punch(client, auth_headers):
    """
    Cenário 1.3 e FR-006:
    Reenvio da mesma batida com mesmo idempotency_key retorna o comprovante original
    sem gerar nova linha ou novo NSR.
    """
    key = f"idemp-sync-replay-{uuid.uuid4()}"
    payload = {
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": "2026-11-04T09:00:00-03:00",
                "marcador_monotonico": "7001",
                "idempotency_key": key
            }
        ]
    }

    res1 = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res1.status_code == 200
    nsr1 = res1.json()["comprovantes"][0]["nsr"]

    # Reenvio idêntico
    res2 = client.post("/api/ponto/sincronizar", json=payload, headers=auth_headers)
    assert res2.status_code == 200
    nsr2 = res2.json()["comprovantes"][0]["nsr"]

    assert nsr1 == nsr2

    from sqlalchemy import text
    with get_connection() as conn:
        count = conn.execute(
            text("SELECT COUNT(*) FROM marcacoes WHERE idempotency_key = :key"),
            {"key": key},
        ).scalar_one()

    assert count == 1

def test_single_punch_registration_in_offline_mode(client, auth_headers):
    """
    FR-008:
    O endpoint /api/ponto/registrar também aceita batida com indicador_conexao='1',
    preservando data_hora_marcacao e marcador_monotonico.
    """
    orig_ts = "2026-11-04T10:30:00-03:00"
    monotonico = "8001"
    key = f"single-offline-reg-{uuid.uuid4()}"

    payload = {
        "senha": "colab123",
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "data_hora_marcacao": orig_ts,
        "marcador_monotonico": monotonico,
        "idempotency_key": key
    }

    res = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
    assert res.status_code == 200, f"Falha no registro: {res.text}"
    data = res.json()
    comp = data["comprovante"]

    assert comp["data_hora_marcacao"] == orig_ts
    assert comp["marcador_monotonico"] == monotonico
    assert comp["modo"] == "Offline (Sincronizado)"

    nsr = comp["nsr"]
    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT data_hora_marcacao, marcador_monotonico, indicador_conexao FROM marcacoes WHERE nsr = :nsr"),
            {"nsr": nsr},
        ).mappings().first()

    assert row["data_hora_marcacao"] == orig_ts
    assert row["marcador_monotonico"] == monotonico
    assert row["indicador_conexao"] == "1"

