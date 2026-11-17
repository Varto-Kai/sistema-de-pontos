"""Testes de Integração — TASK-119: Drilldown Lateral em Modalidades de Escala."""
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_drilldown_escalas_colaboradores_e_status_hoje(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    reset_ambiente()
    init_db()
    client = TestClient(app)

    gestor_hdrs = {"Authorization": f"Bearer {_login(client, 'gestor@tangerino.com.br', 'gestor123')}"}
    colab_hdrs = {"Authorization": f"Bearer {_login(client, 'colaborador@tangerino.com.br', 'colab123')}"}

    conn = get_connection()
    c = conn.cursor()

    # 1. Atualiza colaborador 2 para escala 12x36 e colaborador 3 para 6x1
    c.execute("UPDATE colaboradores SET escala_tipo = '12x36', horario_entrada = '07:00', horario_saida = '19:00' WHERE id = 2;")
    c.execute("UPDATE colaboradores SET escala_tipo = '6x1', horario_entrada = '14:00', horario_saida = '22:00' WHERE id = 3;")
    conn.commit()
    conn.close()

    # 2. Usuário colaborador comum não tem acesso à listagem de escalas da equipe -> HTTP 403
    r_colab = client.get("/api/escalas/colaboradores?modalidade=12x36", headers=colab_hdrs)
    assert r_colab.status_code == 403

    # 3. Gestor consulta a modalidade 12x36
    r_gestor_12x36 = client.get("/api/escalas/colaboradores?modalidade=12x36", headers=gestor_hdrs)
    assert r_gestor_12x36.status_code == 200, r_gestor_12x36.text
    data_12x36 = r_gestor_12x36.json()

    assert data_12x36["modalidade"] == "12x36"
    assert data_12x36["total"] >= 1
    colabs_12x36 = data_12x36["colaboradores"]
    assert any(col["id"] == 2 for col in colabs_12x36)
    target = next(col for col in colabs_12x36 if col["id"] == 2)
    assert target["escala_tipo"] == "12x36"
    assert target["horario_entrada"] == "07:00"
    assert target["horario_saida"] == "19:00"
    assert "status_hoje" in target

    # 4. Gestor consulta modalidade 5x2 (padrão)
    r_gestor_5x2 = client.get("/api/escalas/colaboradores?modalidade=5x2", headers=gestor_hdrs)
    assert r_gestor_5x2.status_code == 200, r_gestor_5x2.text
    data_5x2 = r_gestor_5x2.json()
    assert data_5x2["modalidade"] == "5x2"
    assert data_5x2["total"] >= 1
