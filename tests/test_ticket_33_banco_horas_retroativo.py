"""Testes de Integração — TASK-120: Filtro de Competência (Mês a Mês) no Banco de Horas."""
from datetime import date
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_banco_horas_competencia_aberta_e_fechada_hibrido(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    gestor_token = _login(client, "gestor@tangerino.com.br", "gestor123")
    colab_token = _login(client, "colaborador@tangerino.com.br", "colab123")
    gestor_hdrs = {"Authorization": f"Bearer {gestor_token}"}
    colab_hdrs = {"Authorization": f"Bearer {colab_token}"}

    hoje = date.today()
    mes_atual = f"{hoje.year:04d}-{hoje.month:02d}"

    # 1. Consulta competência aberta (atual) pelo gestor
    r_aberta = client.get(f"/api/banco-horas/competencia?mes_ano={mes_atual}", headers=gestor_hdrs)
    assert r_aberta.status_code == 200, r_aberta.text
    data_aberta = r_aberta.json()
    assert data_aberta["mes_ano"] == mes_atual
    assert data_aberta["status_competencia"] == "ABERTO"
    assert "saldo_competencia_minutos" in data_aberta
    assert "saldo_competencia_formatado" in data_aberta
    assert "posicao_acumulada_ciclo_minutos" in data_aberta
    assert "competencias_disponiveis" in data_aberta
    assert len(data_aberta["competencias_disponiveis"]) >= 12

    # 2. Consulta competência aberta pelo colaborador comum
    r_colab = client.get(f"/api/banco-horas/competencia?mes_ano={mes_atual}", headers=colab_hdrs)
    assert r_colab.status_code == 200, r_colab.text
    data_colab = r_colab.json()
    assert data_colab["mes_ano"] == mes_atual
    assert data_colab["status_competencia"] == "ABERTO"

    # 3. Simula uma competência passada fechada com snapshot imutável em espelho_mensal
    mes_fechado = "2026-10"
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO competencias (empresa_id, mes_ano, status, versao_atual, fechado_por, fechado_em)
        VALUES (1, ?, 'FECHADO', 1, 'Gestor RH Teste', '2026-10-31 23:59:00');
        """,
        (mes_fechado,),
    )
    # Insere snapshot de espelho_mensal para colaborador 2 (Beatriz) e colaborador 1
    c.execute(
        """
        INSERT INTO espelho_mensal (
            colaborador_id, mes_ano, versao, total_horas_trabalhadas,
            total_horas_extras_50, total_horas_extras_100, total_adicional_noturno,
            saldo_mes_minutos, status
        ) VALUES (2, ?, 1, '176:00', '10:00', '02:00', '00:00', 720, 'FECHADO');
        """,
        (mes_fechado,),
    )
    conn.commit()
    conn.close()

    # 4. Consulta competência fechada com snapshot imutável
    r_fechada = client.get(f"/api/banco-horas/competencia?mes_ano={mes_fechado}&colaborador_id=2", headers=gestor_hdrs)
    assert r_fechada.status_code == 200, r_fechada.text
    data_fechada = r_fechada.json()
    assert data_fechada["mes_ano"] == mes_fechado
    assert data_fechada["status_competencia"] == "FECHADO"
    assert data_fechada["saldo_competencia_minutos"] == 720
    assert "+12:00" in data_fechada["saldo_competencia_formatado"] or "+12h" in data_fechada["saldo_competencia_formatado"]
    assert data_fechada["fechado_por"] == "Gestor RH Teste"

    # 5. Verifica se gestor/dashboard-summary aceita parâmetro mes_ano
    r_summary = client.get(f"/api/gestor/dashboard-summary?mes_ano={mes_fechado}", headers=gestor_hdrs)
    assert r_summary.status_code == 200, r_summary.text
    data_summary = r_summary.json()
    assert data_summary.get("mes_ano") == mes_fechado
