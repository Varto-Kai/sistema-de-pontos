import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection
from reset_ambiente import reset_ambiente

@pytest.fixture(autouse=True)
def setup_test_env():
    reset_ambiente()

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha no login: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_idempotency_returns_same_receipt_without_new_nsr(client, auth_headers):
    """
    Cenário 1.3: Batida duplicada por reenvio
    Mesmo idempotency_key deve retornar o mesmo comprovante e não consumir novo NSR.
    """
    key = "test-idemp-uuid-999"
    payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "idempotency_key": key
    }

    # 1ª requisição
    res1 = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
    assert res1.status_code == 200, f"Falha no primeiro envio: {res1.text}"
    data1 = res1.json()
    assert "comprovante" in data1
    nsr1 = data1["comprovante"]["nsr"]

    # 2ª requisição idêntica com mesma chave
    res2 = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
    assert res2.status_code == 200, f"Falha no reenvio idempotente: {res2.text}"
    data2 = res2.json()
    nsr2 = data2["comprovante"]["nsr"]

    # Mesmíssimo NSR retornado, sem duplicação
    assert nsr1 == nsr2

    # Verificar no banco de dados que só existe 1 registro com esse idempotency_key
    from sqlalchemy import text
    with get_connection() as conn:
        count = conn.execute(
            text("SELECT COUNT(*) FROM marcacoes WHERE idempotency_key = :key"),
            {"key": key},
        ).scalar_one()
    assert count == 1

def test_rep_p_does_not_block_beyond_four_punches_or_deviations(client, auth_headers):
    """
    Cenário 1.1 / FR-001, FR-005, FR-007 e Portaria 671:
    O REP-P não bloqueia horários e não impõe limite de 4 batidas.
    """
    # Realizar 5 batidas consecutivas com chaves distintas
    nsrs = []
    for i in range(1, 6):
        payload = {
            "senha": "colab123",
            "tipo_coletor": "02",
            "idempotency_key": f"test-seq-over-four-{i}"
        }
        res = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
        assert res.status_code == 200, f"Batida {i} rejeitada indevidamente: {res.text}"
        nsrs.append(res.json()["comprovante"]["nsr"])

    # Todos os 5 NSRs devem ser únicos e crescentes
    assert len(set(nsrs)) == 5
    assert nsrs == sorted(nsrs)

def test_short_interval_punches_flagged_as_possible_duplicity(client, auth_headers):
    """
    Cenário 1.4: Duas batidas legítimas em sequência curta (< 60s)
    O sistema deve aceitar e marcar com alerta 'POSSIVEL_DUPLICIDADE'.
    """
    res1 = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "tipo_coletor": "02",
        "idempotency_key": "short-seq-1"
    }, headers=auth_headers)
    assert res1.status_code == 200

    res2 = client.post("/api/ponto/registrar", json={
        "senha": "colab123",
        "tipo_coletor": "02",
        "idempotency_key": "short-seq-2"
    }, headers=auth_headers)
    assert res2.status_code == 200
    nsr2 = res2.json()["comprovante"]["nsr"]

    # Verificar no banco que a segunda batida recebeu alerta POSSIVEL_DUPLICIDADE
    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT alerta_auditoria FROM marcacoes WHERE nsr = :nsr"),
            {"nsr": nsr2},
        ).mappings().first()
        alerta = row["alerta_auditoria"]
    assert alerta is not None
    assert "POSSIVEL_DUPLICIDADE" in alerta

def test_concurrent_punches_receive_strictly_consecutive_nsrs(client, clean_environment, auth_headers):
    """
    Cenário 1.6 / FR-002: Atribuição de NSR atômica e consecutiva sob concorrência
    """
    import concurrent.futures

    def registrar_batida(idx):
        return client.post("/api/ponto/registrar", json={
            "senha": "colab123",
            "tipo_coletor": "02",
            "idempotency_key": f"concurrent-key-{idx}"
        }, headers=auth_headers)

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(registrar_batida, i) for i in range(10)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    # Todas devem responder 200
    for r in results:
        assert r.status_code == 200, f"Falha na batida concorrente: {r.text}"

    nsrs = [r.json()["comprovante"]["nsr"] for r in results]
    nsrs.sort()

    # Devem ser exatamente 10 NSRs estritamente consecutivos sem lacunas
    assert len(nsrs) == 10
    assert len(set(nsrs)) == 10
    for i in range(len(nsrs) - 1):
        assert nsrs[i+1] == nsrs[i] + 1, f"Lacuna detectada entre {nsrs[i]} e {nsrs[i+1]}"


def test_web_selfie_sem_matching_grava_score_none_e_preserva_no_replay(client, auth_headers):
    """
    Selfies enviadas por Web/Mobile sem matching biométrico devem gravar reconhecimento_facial_score=None
    e exibir rótulo honesto de foto de auditoria sem validação biométrica, inclusive no replay idempotente.
    """
    payload = {
        "senha": "colab123",
        "tipo_coletor": "02",
        "foto_base64": "data:image/jpeg;base64,/9j/4AAQSkZJRg==_WEB_SELFIE",
        "idempotency_key": "test-web-selfie-replay-01"
    }

    res1 = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
    assert res1.status_code == 200, res1.text
    d1 = res1.json()
    assert d1["reconhecimento_facial_score"] is None
    assert d1["comprovante"]["reconhecimento_facial"] == "Foto de auditoria registrada (sem validação biométrica)"

    res2 = client.post("/api/ponto/registrar", json=payload, headers=auth_headers)
    assert res2.status_code == 200, res2.text
    d2 = res2.json()
    assert d2["comprovante"]["nsr"] == d1["comprovante"]["nsr"]
    assert d2["reconhecimento_facial_score"] is None
    assert d2["comprovante"]["reconhecimento_facial"] == "Foto de auditoria registrada (sem validação biométrica)"

    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT reconhecimento_facial_score FROM marcacoes WHERE idempotency_key = :key"),
            {"key": "test-web-selfie-replay-01"},
        ).mappings().first()
    assert row is not None
    assert row["reconhecimento_facial_score"] is None

