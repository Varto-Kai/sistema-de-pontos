import uuid
import base64
import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from backend.main import app
from backend.security import SecurityEngine
from backend.database import get_connection

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def colab_token(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert res.status_code == 200
    return res.json()["access_token"]

@pytest.fixture
def gestor_token(client):
    res = client.post("/api/auth/login", json={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert res.status_code == 200
    return res.json()["access_token"]

@pytest.fixture
def admin_token(client):
    res = client.post("/api/auth/login", json={"email": "admin@tangerino.com.br", "senha": "admin123"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_emissao_credencial_offline_sucesso(client, colab_token):
    """TASK-044: Emissão de credencial offline com senha válida e device_id persistente."""
    device_id = "test-device-uuid-12345"
    res = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["sucesso"] is True
    assert data["colaborador_id"] == 1
    assert data["device_id"] == device_id
    assert "credencial_id" in data
    assert "segredo" in data
    assert data["ttl_horas"] == 72


def test_emissao_credencial_offline_senha_incorreta(client, colab_token):
    """TASK-044: Tentativa de emitir credencial com senha incorreta é rejeitada (401)."""
    res = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "senha_errada_xyz", "device_id": "device-001"},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 401
    assert "Senha incorreta" in res.json()["detail"]


def test_emissao_credencial_offline_admin_sem_colaborador(client, admin_token):
    """TASK-044: Usuário sem vínculo de colaborador ativo não pode emitir credencial offline (400)."""
    res = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "admin123", "device_id": "device-admin"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 400
    assert "sem perfil de colaborador" in res.json()["detail"]


def test_sincronizacao_offline_com_assinatura_valida(client, colab_token):
    """TASK-044: Batida offline assinada com HMAC-SHA256 é aceita e selada com NSR (200)."""
    device_id = f"device-{uuid.uuid4()}"
    # 1. Emite credencial
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_cred.status_code == 200
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    # 2. Monta batida offline e assina
    idemp = f"punch-offline-sig-{uuid.uuid4()}"
    ts = "2026-11-05T08:00:00-03:00"
    batida = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": idemp,
        "marcador_monotonico": "1730800000000",
        "data_hora_marcacao": ts,
        "latitude": -23.5614,
        "longitude": -46.6558
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, batida)
    assinatura = SecurityEngine.sign_offline_message(segredo_bytes, canonical)
    batida["assinatura_offline"] = assinatura

    # 3. Sincroniza
    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [batida]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    assert sync_data["sucesso"] is True
    assert sync_data["total_sincronizado"] == 1
    comp = sync_data["comprovantes"][0]
    assert comp["nsr"] > 0
    assert comp["modo"] == "Offline (Sincronizado)"


def test_sincronizacao_offline_assinatura_adulterada(client, colab_token):
    """TASK-044: Alterar o horário ou marcador da batida após assinar resulta em 401."""
    device_id = f"device-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    batida = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"tamper-{uuid.uuid4()}",
        "marcador_monotonico": "100",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, batida)
    assinatura = SecurityEngine.sign_offline_message(segredo_bytes, canonical)
    batida["assinatura_offline"] = assinatura

    # Atacante altera a data_hora_marcacao da batida enviada
    batida["data_hora_marcacao"] = "2026-11-05T07:55:00-03:00"

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [batida]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 401
    assert "Assinatura offline inválida" in res_sync.json()["detail"]


def test_sincronizacao_offline_credencial_de_terceiro(client, colab_token, gestor_token):
    """TASK-044: Tentar assinar com credencial offline de outro colaborador é bloqueado (403)."""
    # Gestor (colaborador_id = 2) emite credencial
    device_id = f"device-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "gestor123", "device_id": device_id},
        headers={"Authorization": f"Bearer {gestor_token}"}
    )
    cred_gestor = res_cred.json()
    cred_id = cred_gestor["credencial_id"]
    segredo_bytes = base64.b64decode(cred_gestor["segredo"])

    # Colaborador (colaborador_id = 1) tenta usar credencial do gestor
    batida = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"cross-{uuid.uuid4()}",
        "marcador_monotonico": "200",
        "data_hora_marcacao": "2026-11-05T09:00:00-03:00",
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, batida)
    batida["assinatura_offline"] = SecurityEngine.sign_offline_message(segredo_bytes, canonical)

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [batida]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 403
    assert "pertence a outro colaborador" in res_sync.json()["detail"]


def test_sincronizacao_offline_sem_prova_de_presenca(client, colab_token):
    """TASK-044: Batida sem senha e sem assinatura offline é rejeitada (401)."""
    batida = {
        "colaborador_id": 1,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"no-proof-{uuid.uuid4()}",
        "marcador_monotonico": "300",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    res = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [batida]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res.status_code == 401
    assert "sem prova de presença" in res.json()["detail"]


def test_vetor_fixo_assinatura_offline():
    """
    TASK-044: Vetor fixo para paridade exata de serialização canônica
    e HMAC-SHA256 com a implementação WebCrypto no frontend.
    """
    cred_id = "00000000-0000-0000-0000-000000000001"
    batida = {
        "idempotency_key": "fixed-idemp-key-1234",
        "data_hora_marcacao": "2026-11-05T08:30:00-03:00",
        "marcador_monotonico": "1730800000000",
        "tipo_coletor": "02",
        "device_id": "device-fixed-xyz",
        "latitude": -23.5614,
        "longitude": -46.6558,
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, batida)
    expected_canonical = (
        b"v1\n"
        b"00000000-0000-0000-0000-000000000001\n"
        b"fixed-idemp-key-1234\n"
        b"2026-11-05T08:30:00-03:00\n"
        b"1730800000000\n"
        b"02\n"
        b"device-fixed-xyz\n"
        b"-23.5614\n"
        b"-46.6558"
    )
    assert canonical == expected_canonical

    dummy_secret = b"KAIROS_FIXED_TEST_SECRET_32BYTES!"[:32]
    sig_b64 = SecurityEngine.sign_offline_message(dummy_secret, canonical)
    assert SecurityEngine.verify_offline_signature(dummy_secret, canonical, sig_b64) is True

