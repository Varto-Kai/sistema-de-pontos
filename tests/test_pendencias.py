"""Testes de Integração — Central de Pendências BFF & Processamento em Lote (Sprint 1)."""
from fastapi.testclient import TestClient
from sqlalchemy import text

from backend.database import get_connection
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_central_pendencias_bff_rbacs_e_lote(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    client = TestClient(app)

    colab_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@kairos.com.br', 'colab123')}"}
    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@kairos.com.br', 'gestor123')}"}
    admin_hdrs = {"Authorization": f"Bearer {_login(client, 'admin@kairos.com.br', 'admin123')}"}

    # 1. Colaborador cria um ajuste comum (PENDENTE)
    r_aj = client.post(
        "/api/ajustes",
        headers=colab_hdrs,
        json={
            "colaborador_id": 1,
            "data_ajuste": "2026-05-05",
            "hora_ajuste": "08:02",
            "tipo_ajuste": "INCLUSAO_PONTO",
            "justificativa": "Esqueci de registrar a entrada",
            "motivo_legal": "Art. 74 CLT",
        },
    )
    assert r_aj.status_code == 200, r_aj.text
    ajuste_id = r_aj.json()["ajuste_id"]

    # 2. Colaborador submete um atestado médico com CID (PENDENTE)
    r_at = client.post(
        "/api/atestados",
        headers=colab_hdrs,
        data={
            "data_inicio": "2026-05-18",
            "data_fim": "2026-05-18",
            "horas_abono": "4",
            "justificativa": "Consulta oftalmológica",
            "cid": "H52.1",
        },
    )
    assert r_at.status_code == 201, r_at.text
    atestado_id = r_at.json()["id"]

    # 3. Insere uma inconsistência aberta para colaborador 1
    with get_connection() as conn:
        inconsistencia_id = int(
            conn.execute(
                text("""
                    INSERT INTO inconsistencias_coleta (colaborador_id, data, tipo_inconsistencia, descricao, status, criado_em)
                    VALUES (1, '2026-05-04', 'MARCACAO_IMPAR', 'Faltou batida de saída', 'ABERTA', '2026-05-04 20:00:00')
                    RETURNING id
                """)
            ).scalar_one()
        )
        conn.commit()

    # Colaborador comum -> HTTP 403
    assert client.get("/api/pendencias", headers=colab_hdrs).status_code == 403

    # Gestor enxerga as 3 pendências da sua equipe, com CID mascarado no item ATESTADO
    r_pend_g = client.get("/api/pendencias", headers=gestor_hdrs)
    assert r_pend_g.status_code == 200, r_pend_g.text
    pg = r_pend_g.json()
    assert pg["totais"]["AJUSTE"] >= 1
    assert pg["totais"]["ATESTADO"] >= 1
    assert pg["totais"]["INCONSISTENCIA"] >= 1

    item_at_g = next(i for i in pg["itens"] if i["tipo"] == "ATESTADO" and i["id"] == atestado_id)
    assert item_at_g["sigilo_medico"] is True
    assert item_at_g["cid"] is None

    # Admin enxerga o CID completo e pode filtrar por tipo=ATESTADO
    r_pend_a = client.get("/api/pendencias?tipo=ATESTADO", headers=admin_hdrs)
    assert r_pend_a.status_code == 200
    pa = r_pend_a.json()
    item_at_a = next(i for i in pa["itens"] if i["id"] == atestado_id)
    assert item_at_a["cid"] == "H52.1"

    # Gestor aprova/resolve as 3 pendências em lote!
    r_lote = client.post(
        "/api/pendencias/aprovar-lote",
        headers=gestor_hdrs,
        json={
            "acao": "APROVAR",
            "justificativa_decisao": "Homologado em lote",
            "itens": [
                {"tipo": "AJUSTE", "id": ajuste_id},
                {"tipo": "ATESTADO", "id": atestado_id},
                {"tipo": "INCONSISTENCIA", "id": inconsistencia_id},
            ],
        },
    )
    assert r_lote.status_code == 200, r_lote.text
    lote_data = r_lote.json()
    assert lote_data["sucesso"] is True
    assert lote_data["total_sucesso"] == 3
    assert lote_data["total_erros"] == 0

    # Fila filtrada não retorna mais nenhum desses 3 itens
    r_pend_after = client.get("/api/pendencias", headers=gestor_hdrs)
    assert r_pend_after.status_code == 200
    remaining_keys = {(i["tipo"], i["id"]) for i in r_pend_after.json()["itens"]}
    assert ("AJUSTE", ajuste_id) not in remaining_keys
    assert ("ATESTADO", atestado_id) not in remaining_keys
    assert ("INCONSISTENCIA", inconsistencia_id) not in remaining_keys
