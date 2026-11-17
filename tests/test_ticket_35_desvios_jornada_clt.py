"""Testes de Integração — TASK-122: Painel de Desvios de Jornada e Matriz de Risco CLT."""
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_painel_desvios_jornada_matriz_risco_clt(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    gestor_token = _login(client, "gestor@tangerino.com.br", "gestor123")
    colab_token = _login(client, "colaborador@tangerino.com.br", "colab123")
    gestor_hdrs = {"Authorization": f"Bearer {gestor_token}"}
    colab_hdrs = {"Authorization": f"Bearer {colab_token}"}

    # 1. Colaborador comum não pode acessar os analíticos de risco trabalhista (403)
    r_colab = client.get("/api/analiticos/desvios-jornada?periodo=mensal", headers=colab_hdrs)
    assert r_colab.status_code == 403

    # 2. Insere colaborador em situação crítica (Art. 59 CLT: saldo excedente > 40h) e outro em atenção (débito > 10%)
    conn = get_connection()
    c = conn.cursor()
    # Colaborador 2 com 45h positivas acumuladas (2700 min) -> CRÍTICO
    c.execute("UPDATE colaboradores SET saldo_banco_minutos = 2700, departamento = 'Operações' WHERE id = 2;")
    # Colaborador 3 com -25h negativas (-1500 min) -> ATENÇÃO
    c.execute("UPDATE colaboradores SET saldo_banco_minutos = -1500, departamento = 'Atendimento' WHERE id = 3;")
    conn.commit()
    conn.close()

    # 3. Gestor consulta a matriz de risco mensal
    r_mensal = client.get("/api/analiticos/desvios-jornada?periodo=mensal", headers=gestor_hdrs)
    assert r_mensal.status_code == 200, r_mensal.text
    data_mensal = r_mensal.json()

    assert data_mensal["periodo"] == "mensal"
    assert "kpis" in data_mensal
    assert "departamentos" in data_mensal

    kpis = data_mensal["kpis"]
    assert kpis["total_colaboradores_criticos"] >= 1
    assert kpis["total_colaboradores_atencao"] >= 1
    assert kpis["passivo_horas_excedentes_total"] >= 45.0

    deptos = data_mensal["departamentos"]
    assert len(deptos) >= 2

    # Departamento 'Operações' deve estar como CRÍTICO
    depto_op = next(d for d in deptos if d["departamento"] == "Operações")
    assert depto_op["nivel_risco"] == "CRITICO"
    assert any("Art. 59" in m or "40h" in m or "excedente" in m.lower() for m in depto_op["motivos"])

    # 4. Gestor consulta a visão semanal
    r_semanal = client.get("/api/analiticos/desvios-jornada?periodo=semanal", headers=gestor_hdrs)
    assert r_semanal.status_code == 200, r_semanal.text
    data_semanal = r_semanal.json()
    assert data_semanal["periodo"] == "semanal"
    assert "kpis" in data_semanal
