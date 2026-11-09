"""
Milestone M3 Adversarial Stress Verification Suite (Challenger M3-2)
Stress-testing monotonic sequence ordering, queue idempotency, batch replay,
expired credentials, device mismatch, signature tampering, and hash chaining.
"""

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


def test_adversarial_shuffled_monotonic_batch_sorting(client, colab_token):
    """
    Adversarial Challenge: Batches of punches arrive in inverted or random order.
    The backend MUST sort by monotonic sequence prior to ledger entry,
    ensuring consecutive NSRs align with causal order and hash chaining is preserved.
    """
    device_id = f"device-stress-order-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_cred.status_code == 200
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    # Build 4 punches with monotonic markers 1001, 1002, 1003, 1004
    base_ts = datetime(2026, 11, 5, 8, 0, 0)
    punches = []
    for i in range(4):
        p_ts = (base_ts + timedelta(hours=i*2)).strftime("%Y-%m-%dT%H:%M:%S-03:00")
        p_key = f"shuffled-mono-{uuid.uuid4()}"
        mono_seq = f"{1001 + i}"
        p = {
            "colaborador_id": 1,
            "credencial_offline_id": cred_id,
            "device_id": device_id,
            "tipo_coletor": "01",
            "indicador_conexao": "1",
            "idempotency_key": p_key,
            "marcador_monotonico": mono_seq,
            "data_hora_marcacao": p_ts,
            "latitude": -23.5614,
            "longitude": -46.6558
        }
        canonical = SecurityEngine.canonical_offline_message(cred_id, p)
        p["assinatura_offline"] = SecurityEngine.sign_offline_message(segredo_bytes, canonical)
        punches.append(p)

    # Shuffled / completely reversed order: [1004, 1002, 1003, 1001]
    shuffled_punches = [punches[3], punches[1], punches[2], punches[0]]

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": shuffled_punches},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    assert sync_data["sucesso"] is True
    assert sync_data["total_sincronizado"] == 4

    comps = sync_data["comprovantes"]
    # Verify that comprovantes are sorted by monotonic sequence 1001, 1002, 1003, 1004
    monos_returned = [c["marcador_monotonico"] for c in comps]
    assert monos_returned == ["1001", "1002", "1003", "1004"]

    # Verify NSRs are strictly consecutive
    nsrs = [c["nsr"] for c in comps]
    for i in range(1, len(nsrs)):
        assert nsrs[i] == nsrs[i-1] + 1

    # Verify SHA-256 hash chaining in the database
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "SELECT nsr, hash_sha256, hash_anterior FROM marcacoes WHERE nsr IN (?, ?, ?, ?) ORDER BY nsr ASC",
        tuple(nsrs)
    )
    rows = c.fetchall()
    conn.close()

    assert len(rows) == 4
    for i in range(1, 4):
        assert rows[i]["hash_anterior"] == rows[i-1]["hash_sha256"], f"Broken hash chain between NSR {rows[i-1]['nsr']} and {rows[i]['nsr']}"


def test_adversarial_duplicate_idempotency_keys_within_same_batch(client, colab_token):
    """
    Adversarial Challenge: A single batch contains the same idempotency key twice
    (e.g., duplicated by client-side glitch). The backend must process the first,
    recognize the duplicate idempotently, and not crash or create duplicate ledger rows.
    """
    device_id = f"device-intra-batch-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    dup_key = f"intra-batch-dup-{uuid.uuid4()}"
    p1 = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": dup_key,
        "marcador_monotonico": "2001",
        "data_hora_marcacao": "2026-11-05T09:00:00-03:00",
        "latitude": -23.5614,
        "longitude": -46.6558
    }
    p1["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p1)
    )

    # Identical punch repeated in same batch
    p2 = dict(p1)

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p1, p2]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    assert sync_data["sucesso"] is True
    comps = sync_data["comprovantes"]
    assert len(comps) == 2
    # Both receipts must reference the exact same NSR
    assert comps[0]["nsr"] == comps[1]["nsr"]

    # Verify database has exactly 1 row
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as cnt FROM marcacoes WHERE idempotency_key = ?", (dup_key,))
    cnt = c.fetchone()["cnt"]
    conn.close()
    assert cnt == 1, "Duplicate row was inserted for identical idempotency key!"


def test_adversarial_interleaved_replay_and_fresh_punches(client, colab_token):
    """
    Adversarial Challenge: Partial batch replay.
    Batch contains 2 previously synced punches and 2 new punches.
    Backend must return receipts for all 4, assign new consecutive NSRs only to the 2 new ones,
    and maintain overall ledger integrity.
    """
    device_id = f"device-interleaved-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    def make_punch(key_id, mono, time_str):
        p = {
            "colaborador_id": 1,
            "credencial_offline_id": cred_id,
            "device_id": device_id,
            "tipo_coletor": "02",
            "indicador_conexao": "1",
            "idempotency_key": f"interleave-{key_id}-{uuid.uuid4()}",
            "marcador_monotonico": str(mono),
            "data_hora_marcacao": time_str,
            "latitude": -23.5614,
            "longitude": -46.6558
        }
        p["assinatura_offline"] = SecurityEngine.sign_offline_message(
            segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p)
        )
        return p

    p1 = make_punch("p1", 3001, "2026-11-05T08:00:00-03:00")
    p2 = make_punch("p2", 3002, "2026-11-05T12:00:00-03:00")

    # Sync first batch (p1, p2)
    res1 = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p1, p2]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res1.status_code == 200
    nsr1 = res1.json()["comprovantes"][0]["nsr"]
    nsr2 = res1.json()["comprovantes"][1]["nsr"]
    assert nsr2 == nsr1 + 1

    # Prepare batch with p1 (replay), p3 (new), p2 (replay), p4 (new)
    p3 = make_punch("p3", 3003, "2026-11-05T13:00:00-03:00")
    p4 = make_punch("p4", 3004, "2026-11-05T17:00:00-03:00")

    res2 = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p1, p3, p2, p4]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res2.status_code == 200
    comps = res2.json()["comprovantes"]
    assert len(comps) == 4

    # Monotonic order: p1 (3001), p2 (3002), p3 (3003), p4 (3004)
    returned_by_mono = {c["marcador_monotonico"]: c["nsr"] for c in comps}
    assert returned_by_mono["3001"] == nsr1
    assert returned_by_mono["3002"] == nsr2

    nsr3 = returned_by_mono["3003"]
    nsr4 = returned_by_mono["3004"]
    assert nsr3 == nsr2 + 1
    assert nsr4 == nsr3 + 1


def test_adversarial_expired_offline_credential_rejection(client, colab_token):
    """
    Adversarial Challenge: Offline credential with expira_em in the past.
    Must be rejected with HTTP 401 and explicit expiration warning.
    """
    device_id = f"device-expired-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    # Artificially expire the credential in the database
    past_iso = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE credenciais_offline SET expira_em = ? WHERE id = ?", (past_iso, cred_id))
    conn.commit()
    conn.close()

    p = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"expired-punch-{uuid.uuid4()}",
        "marcador_monotonico": "4001",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    p["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p)
    )

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 401
    assert "Credencial offline expirada" in res_sync.json()["detail"]


def test_adversarial_revoked_credential_rejection(client, colab_token):
    """
    Adversarial Challenge: Revoked credential must be rejected with HTTP 401.
    """
    device_id = f"device-revoked-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    # Mark as revoked
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE credenciais_offline SET revogada = 1 WHERE id = ?", (cred_id,))
    conn.commit()
    conn.close()

    p = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"revoked-punch-{uuid.uuid4()}",
        "marcador_monotonico": "5001",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    p["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p)
    )

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 401
    assert "Credencial offline revogada" in res_sync.json()["detail"]


def test_adversarial_device_id_spoofing(client, colab_token):
    """
    Adversarial Challenge: Punch submitted with device_id different from
    the device_id bound to the issued offline credential.
    Must be rejected with HTTP 401.
    """
    legit_device = f"legit-device-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": legit_device},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    spoofed_device = f"spoofed-device-attacker-{uuid.uuid4()}"
    p = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": spoofed_device,
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "idempotency_key": f"spoofed-punch-{uuid.uuid4()}",
        "marcador_monotonico": "6001",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    p["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p)
    )

    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 401
    assert "Dispositivo divergente da credencial offline emitida" in res_sync.json()["detail"]


def test_adversarial_timestamp_and_geo_tampering(client, colab_token):
    """
    Adversarial Challenge: Signature tampering.
    Attacker signs a punch at location A / time A, then modifies latitude or timestamp in transit.
    Backend must detect signature invalidity and reject with HTTP 401.
    """
    device_id = f"device-tamper-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    p = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "idempotency_key": f"tamper-sig-{uuid.uuid4()}",
        "marcador_monotonico": "7001",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
        "latitude": -23.5614,
        "longitude": -46.6558
    }
    canonical = SecurityEngine.canonical_offline_message(cred_id, p)
    p["assinatura_offline"] = SecurityEngine.sign_offline_message(segredo_bytes, canonical)

    # Attack 1: Modify latitude
    p_tampered_lat = dict(p)
    p_tampered_lat["latitude"] = -23.5000
    res_lat = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p_tampered_lat]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_lat.status_code == 401
    assert "Assinatura offline inválida ou marcação adulterada" in res_lat.json()["detail"]

    # Attack 2: Modify timestamp
    p_tampered_ts = dict(p)
    p_tampered_ts["data_hora_marcacao"] = "2026-11-05T08:05:00-03:00"
    res_ts = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p_tampered_ts]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_ts.status_code == 401
    assert "Assinatura offline inválida ou marcação adulterada" in res_ts.json()["detail"]


def test_adversarial_string_monotonic_markers_shuffled(client, colab_token):
    """
    Adversarial Challenge: Batches with string monotonic markers MONO-<counter>-<perfNow>
    submitted out-of-order. Backend must sort them deterministically and preserve NSR sequence.
    """
    device_id = f"device-str-mono-{uuid.uuid4()}"
    res_cred = client.post(
        "/api/ponto/credencial-offline",
        json={"senha": "colab123", "device_id": device_id},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    cred_data = res_cred.json()
    cred_id = cred_data["credencial_id"]
    segredo_bytes = base64.b64decode(cred_data["segredo"])

    p1 = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "idempotency_key": f"str-mono-1-{uuid.uuid4()}",
        "marcador_monotonico": "MONO-1001-12345",
        "data_hora_marcacao": "2026-11-05T08:00:00-03:00",
    }
    p1["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p1)
    )

    p2 = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "idempotency_key": f"str-mono-2-{uuid.uuid4()}",
        "marcador_monotonico": "MONO-1002-12346",
        "data_hora_marcacao": "2026-11-05T12:00:00-03:00",
    }
    p2["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p2)
    )

    p3 = {
        "colaborador_id": 1,
        "credencial_offline_id": cred_id,
        "device_id": device_id,
        "tipo_coletor": "01",
        "indicador_conexao": "1",
        "idempotency_key": f"str-mono-3-{uuid.uuid4()}",
        "marcador_monotonico": "MONO-1003-12347",
        "data_hora_marcacao": "2026-11-05T13:00:00-03:00",
    }
    p3["assinatura_offline"] = SecurityEngine.sign_offline_message(
        segredo_bytes, SecurityEngine.canonical_offline_message(cred_id, p3)
    )

    # Shuffled submission: p3, p1, p2
    res_sync = client.post(
        "/api/ponto/sincronizar",
        json={"batidas": [p3, p1, p2]},
        headers={"Authorization": f"Bearer {colab_token}"}
    )
    assert res_sync.status_code == 200, res_sync.text
    sync_data = res_sync.json()
    comps = sync_data["comprovantes"]
    assert len(comps) == 3

    # Must be sorted MONO-1001-..., MONO-1002-..., MONO-1003-...
    assert comps[0]["marcador_monotonico"] == "MONO-1001-12345"
    assert comps[1]["marcador_monotonico"] == "MONO-1002-12346"
    assert comps[2]["marcador_monotonico"] == "MONO-1003-12347"

    assert comps[1]["nsr"] == comps[0]["nsr"] + 1
    assert comps[2]["nsr"] == comps[1]["nsr"] + 1
