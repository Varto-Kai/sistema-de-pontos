"""Testes de Integração e Regras CLT — Gestão de Férias Arts. 129–145 & Event Sourcing (Sprint 3)."""
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.database import get_connection
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def _stream_events(stream_id: str) -> list:
    with get_connection() as conn:
        rows = conn.execute(
            text("SELECT event_type, version FROM event_store WHERE stream_id = :stream_id ORDER BY version ASC"),
            {"stream_id": stream_id},
        ).mappings().all()
        return [dict(r) for r in rows]


def test_fracionamento_valido_e_invalido_trava_dsr_feriado_e_abono():
    reset_ambiente()
    client = TestClient(app)

    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@kairos.com.br', 'admin123')['access_token']}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@kairos.com.br', 'gestor123')['access_token']}"}
    colab1_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@kairos.com.br', 'colab123')['access_token']}"}
    carlos_hdrs = {"Authorization": f"Bearer {_login(client, 'carlos@kairos.com.br', 'carlos123')['access_token']}"}

    # 1. Garante provisionamento automático do saldo (30d)
    r_saldo = client.get("/api/ferias/saldo", headers=colab1_hdrs)
    assert r_saldo.status_code == 200, r_saldo.text
    assert r_saldo.json()["saldo_total_disponivel"] == 30

    # 2. Rejeita período menor que 5 dias (CLT Art. 134 §1º)
    r_lt5 = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={"data_inicio": "2027-01-04", "dias_solicitados": 4},
    )
    assert r_lt5.status_code == 400

    # 3. Trava início nos 2 dias que antecedem DSR/Fim de semana (Quinta e Sexta em 5x2) e Feriado (23/12 antes 25/12)
    for bad_date in ("2026-12-10", "2026-12-11", "2026-12-23"):
        r_trava = client.post(
            "/api/ferias/solicitacoes",
            headers=colab1_hdrs,
            json={"data_inicio": bad_date, "dias_solicitados": 15},
        )
        assert r_trava.status_code == 400, f"Deveria bloquear {bad_date}: {r_trava.text}"

    # 4. Abono pecuniário acima de 1/3 (11 dias) é rejeitado (CLT Art. 143)
    r_abono_over = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={
            "data_inicio": "2027-01-04",
            "dias_solicitados": 15,
            "abono_pecuniario": True,
            "dias_abono": 11,
        },
    )
    assert r_abono_over.status_code == 400

    # 5. Fracionamento válido em 3 períodos (15d + 10d + 5d) com Event Store e CQRS
    r_p1 = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={"data_inicio": "2027-01-04", "dias_solicitados": 15},
    )
    assert r_p1.status_code == 201, r_p1.text
    sol1_id = r_p1.json()["solicitacao"]["id"]

    # Aparece na Central de Pendências (tipo=FERIAS)
    r_pend = client.get("/api/pendencias?tipo=FERIAS", headers=gestor_hdrs)
    assert r_pend.status_code == 200
    assert any(it["tipo"] == "FERIAS" and it["id"] == sol1_id for it in r_pend.json()["itens"])

    # Gestor aprova via /api/ferias/solicitacoes/{id}/decidir
    r_ap1 = client.post(
        f"/api/ferias/solicitacoes/{sol1_id}/decidir",
        headers=gestor_hdrs,
        json={"acao": "APROVAR", "justificativa_decisao": "Aprovado no planejamento da equipe."},
    )
    assert r_ap1.status_code == 200, r_ap1.text
    assert [e["event_type"] for e in _stream_events(f"ferias-{sol1_id}")] == [
        "FeriasSolicitadas",
        "FeriasDecididas",
    ]

    r_p2 = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={"data_inicio": "2027-02-01", "dias_solicitados": 10},
    )
    assert r_p2.status_code == 201, r_p2.text
    sol2_id = r_p2.json()["solicitacao"]["id"]
    assert client.post(
        f"/api/ferias/solicitacoes/{sol2_id}/decidir",
        headers=gestor_hdrs,
        json={"acao": "APROVAR"},
    ).status_code == 200

    r_p3 = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={"data_inicio": "2027-03-01", "dias_solicitados": 5},
    )
    assert r_p3.status_code == 201, r_p3.text
    sol3_id = r_p3.json()["solicitacao"]["id"]
    assert client.post(
        f"/api/ferias/solicitacoes/{sol3_id}/decidir",
        headers=gestor_hdrs,
        json={"acao": "APROVAR"},
    ).status_code == 200

    # 4º fracionamento proibido mesmo que houvesse saldo (ou sem saldo) -> 400
    r_p4 = client.post(
        "/api/ferias/solicitacoes",
        headers=colab1_hdrs,
        json={"data_inicio": "2027-04-05", "dias_solicitados": 5},
    )
    assert r_p4.status_code == 400

    r_saldo_fim = client.get("/api/ferias/saldo", headers=colab1_hdrs).json()
    assert r_saldo_fim["saldo_total_disponivel"] == 0
    assert r_saldo_fim["periodos_aquisitivos"][0]["status"] == "QUITADO"

    # 6. Carlos (colab 3): impede fracionamento sem nenhum período >= 14 dias
    # Ex: 10d + 10d deixaria apenas 10d (< 14) sem nenhum >= 14d -> segunda solicitação falha!
    assert client.post(
        "/api/ferias/solicitacoes",
        headers=carlos_hdrs,
        json={"data_inicio": "2027-02-01", "dias_solicitados": 10},
    ).status_code == 201
    r_no14 = client.post(
        "/api/ferias/solicitacoes",
        headers=carlos_hdrs,
        json={"data_inicio": "2027-03-01", "dias_solicitados": 10},
    )
    assert r_no14.status_code == 400

    # Gestor aprova abono pecuniário de até 10 dias não gera erro para outro fluxo admin
    r_list_admin = client.get("/api/ferias/solicitacoes?colaborador_id=1", headers=admin_hdrs)
    assert r_list_admin.status_code == 200
    assert len(r_list_admin.json()["solicitacoes"]) == 3


def test_alerta_dobro_clt_e_coleta_livre_durante_ferias_homologadas():
    reset_ambiente()
    client = TestClient(app)

    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@kairos.com.br', 'admin123')['access_token']}"}
    colab1_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@kairos.com.br', 'colab123')['access_token']}"}

    # Força período aquisitivo próximo do limite (20 dias para dobra CLT Art. 137)
    hoje = date.today()
    limite_20d = (hoje + timedelta(days=20)).isoformat()
    with get_connection() as conn:
        conn.execute(
            text("""
                INSERT INTO periodos_aquisitivos (
                    colaborador_id, inicio_periodo, fim_periodo,
                    dias_direito, dias_gozados, dias_vendidos,
                    data_limite_concessao, status
                ) VALUES (1, '2024-12-01', '2025-11-30', 30, 0, 0, :limite_20d, 'DISPONIVEL')
            """),
            {"limite_20d": limite_20d},
        )
        conn.commit()

    r_saldo = client.get("/api/ferias/saldo", headers=colab1_hdrs)
    assert r_saldo.status_code == 200
    assert r_saldo.json()["possui_alerta_dobro"] is True
    assert r_saldo.json()["periodos_aquisitivos"][0]["alerta_nivel"] == "CRITICO_30_DIAS"

    # Cria férias homologada cobrindo a data de hoje para validar Portaria 671 (coleta livre + alerta passivo)
    with get_connection() as conn:
        pa_id = conn.execute(
            text("SELECT id FROM periodos_aquisitivos WHERE colaborador_id = 1 ORDER BY id ASC LIMIT 1")
        ).scalar_one()
        ontem = (hoje - timedelta(days=1)).isoformat()
        depois = (hoje + timedelta(days=13)).isoformat()
        conn.execute(
            text("""
                INSERT INTO solicitacoes_ferias (
                    colaborador_id, periodo_aquisitivo_id, data_inicio, data_fim,
                    dias_solicitados, abono_pecuniario, dias_abono, adiantamento_13,
                    status, alerta_dobro_clt, criado_em
                ) VALUES (1, :pa_id, :ontem, :depois, 15, 0, 0, 0, 'APROVADA', 1, :hoje)
            """),
            {"pa_id": pa_id, "ontem": ontem, "depois": depois, "hoje": hoje.isoformat()},
        )
        conn.commit()

    # Coleta de ponto durante férias DEVE retornar HTTP 200 (Portaria MTP 671 — proibida recusa)
    r_bater = client.post(
        "/api/ponto/registrar",
        headers=colab1_hdrs,
        json={"senha": "colab123", "latitude": -23.55, "longitude": -46.63},
    )
    assert r_bater.status_code == 200, r_bater.text

    mes_ano_atual = hoje.strftime("%Y-%m")
    r_trat = client.get(f"/api/tratamento/1/{mes_ano_atual}", headers=admin_hdrs)
    assert r_trat.status_code == 200, r_trat.text
    dia_hoje = next((d for d in r_trat.json()["dias"] if d["data"] == hoje.isoformat()), None)
    assert dia_hoje is not None
    assert dia_hoje["alerta_auditoria"] == "BatidaEmPeriodoDeAfastamento"
