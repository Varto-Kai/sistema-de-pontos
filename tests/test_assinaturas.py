"""Testes de Integração e Compliance — Assinatura Eletrônica Bilateral, Contestação & Retificação (Sprint 2)."""
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def _stream_events(stream_id: str) -> list:
    conn = get_connection()
    try:
        c = conn.cursor()
        c.execute(
            "SELECT event_type, version, payload FROM event_store WHERE stream_id = ? ORDER BY version ASC",
            (stream_id,),
        )
        return [dict(r) for r in c.fetchall()]
    finally:
        conn.close()


def test_fluxo_completo_assinatura_bilateral_contestacao_e_retificacao():
    reset_ambiente()
    init_db()
    client = TestClient(app)

    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@tangerino.com.br', 'admin123')['access_token']}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@tangerino.com.br', 'gestor123')['access_token']}"}
    colab1_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@tangerino.com.br', 'colab123')['access_token']}"}
    carlos_hdrs = {"Authorization": f"Bearer {_login(client, 'carlos@tangerino.com.br', 'carlos123')['access_token']}"}

    # 1. Fecha competência 2026-11 gerando versões iniciais v1
    r_close = client.post("/api/competencias/2026-11/fechar", headers=admin_hdrs)
    assert r_close.status_code == 200, r_close.text

    # 2. RBAC: Colaborador não acessa painel de assinaturas nem contra-assina lote
    assert client.get("/api/assinaturas/painel/2026-11", headers=colab1_hdrs).status_code == 403
    assert (
        client.post(
            "/api/assinaturas/gestor/contra-assinar-lote",
            headers=colab1_hdrs,
            json={"mes_ano": "2026-11", "colaborador_ids": [1]},
        ).status_code
        == 403
    )

    # 3. Colaborador 1 assina espelho v1 -> AGUARDANDO_GESTOR + Evento no EventStore
    r_sign1 = client.post(
        "/api/espelho/assinar",
        headers=colab1_hdrs,
        json={"mes_ano": "2026-11"},
    )
    assert r_sign1.status_code == 200, r_sign1.text
    d_sign1 = r_sign1.json()["dados_assinatura"]
    assert d_sign1["status_assinatura"] == "AGUARDANDO_GESTOR"
    assert d_sign1["versao"] == 1
    assert d_sign1["hash_integridade_espelho"]

    evts_1 = _stream_events("espelho-1-2026-11")
    assert any(e["event_type"] == "EspelhoAssinadoColaborador" for e in evts_1)

    # 4. Gestor (colab 2) tenta auto contra-assinatura -> rejeitada no lote; colab 1 -> HOMOLOGADO
    r_lote = client.post(
        "/api/assinaturas/gestor/contra-assinar-lote",
        headers=gestor_hdrs,
        json={"mes_ano": "2026-11", "colaborador_ids": [1, 2]},
    )
    assert r_lote.status_code == 200, r_lote.text
    lote = r_lote.json()
    assert lote["total_homologados"] == 1
    assert lote["homologados"][0]["colaborador_id"] == 1
    assert lote["homologados"][0]["status_assinatura"] == "HOMOLOGADO"
    assert lote["homologados"][0]["hash_contra_assinatura"]
    assert lote["total_erros"] == 1
    assert lote["erros"][0]["colaborador_id"] == 2

    evts_1_after = _stream_events("espelho-1-2026-11")
    assert [e["event_type"] for e in evts_1_after] == [
        "EspelhoAssinadoColaborador",
        "EspelhoContraAssinadoGestor",
    ]

    # Consulta no /api/tratamento reflete homologação bilateral
    r_trat1 = client.get("/api/tratamento/1/2026-11", headers=colab1_hdrs)
    assert r_trat1.status_code == 200, r_trat1.text
    t1 = r_trat1.json()
    assert t1["assinado"] is True
    assert t1["assinado_gestor"] is True
    assert t1["status_assinatura"] == "HOMOLOGADO"
    assert t1["hash_contra_assinatura"] == lote["homologados"][0]["hash_contra_assinatura"]

    # 5. Carlos (colab 3) contesta v1 -> fica bloqueado de assinar v1 -> Gestor retifica para v2
    r_cont = client.post(
        "/api/espelho/contestar",
        headers=carlos_hdrs,
        json={
            "mes_ano": "2026-11",
            "motivo_contestacao": "Divergência na compensação de banco de horas do dia 10.",
        },
    )
    assert r_cont.status_code == 200, r_cont.text
    assert r_cont.json()["espelho"]["status_assinatura"] == "CONTESTADO"

    # Assinar v1 contestada deve falhar
    r_sign_blocked = client.post(
        "/api/espelho/assinar",
        headers=carlos_hdrs,
        json={"mes_ano": "2026-11"},
    )
    assert r_sign_blocked.status_code == 400

    # Retificação cria v2 preservando v1 contestada
    r_ret = client.post(
        "/api/espelho/retificar",
        headers=gestor_hdrs,
        json={"colaborador_id": 3, "mes_ano": "2026-11"},
    )
    assert r_ret.status_code == 200, r_ret.text
    d_ret = r_ret.json()
    assert d_ret["versao_anterior"] == 1
    assert d_ret["nova_versao"] == 2
    assert d_ret["espelho"]["versao"] == 2
    assert d_ret["espelho"]["status_assinatura"] == "AGUARDANDO_COLABORADOR"

    # Carlos assina v2 e Gestor contra-assina v2
    assert client.post("/api/espelho/assinar", headers=carlos_hdrs, json={"mes_ano": "2026-11"}).status_code == 200
    r_lote3 = client.post(
        "/api/assinaturas/gestor/contra-assinar-lote",
        headers=gestor_hdrs,
        json={"mes_ano": "2026-11", "colaborador_ids": [3]},
    )
    assert r_lote3.status_code == 200
    assert r_lote3.json()["total_homologados"] == 1
    assert r_lote3.json()["homologados"][0]["versao"] == 2

    evts_3 = _stream_events("espelho-3-2026-11")
    assert [e["event_type"] for e in evts_3] == [
        "EspelhoContestado",
        "EspelhoRetificadoVersao",
        "EspelhoAssinadoColaborador",
        "EspelhoContraAssinadoGestor",
    ]

    r_trat3 = client.get("/api/tratamento/3/2026-11", headers=carlos_hdrs)
    assert r_trat3.status_code == 200
    t3 = r_trat3.json()
    assert t3["versao"] == 2
    assert len(t3["versoes"]) == 2
    assert t3["versoes"][0]["versao"] == 2 and t3["versoes"][0]["status_assinatura"] == "HOMOLOGADO"
    assert t3["versoes"][1]["versao"] == 1 and t3["versoes"][1]["status_assinatura"] == "CONTESTADO"

    # 6. Painel de adesão & lembretes
    r_painel = client.get("/api/assinaturas/painel/2026-11", headers=admin_hdrs)
    assert r_painel.status_code == 200, r_painel.text
    painel = r_painel.json()
    assert painel["indicadores"]["homologados"] >= 2
    assert painel["indicadores"]["percentual_adesao"] > 0

    r_lembretes = client.post("/api/assinaturas/lembretes/2026-11", headers=admin_hdrs)
    assert r_lembretes.status_code == 200, r_lembretes.text
    assert r_lembretes.json()["sucesso"] is True
