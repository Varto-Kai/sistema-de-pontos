"""Testes de Integração — TASK-121: Visão Setorial Comparativa de Banco de Horas em Colunas Agrupadas."""
from datetime import date
from fastapi.testclient import TestClient

from backend.database import get_connection, init_db
from backend.main import app
from reset_ambiente import reset_ambiente


def _login(client: TestClient, email: str, senha: str) -> str:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_visao_setorial_banco_horas_e_drilldown(tmp_path, monkeypatch):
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

    # 1. Usuário comum recebe 403 Forbidden
    r_colab = client.get(f"/api/banco-horas/setores?mes_ano={mes_atual}", headers=colab_hdrs)
    assert r_colab.status_code == 403

    # 2. Gestor consulta agregações setoriais
    r_gestor = client.get(f"/api/banco-horas/setores?mes_ano={mes_atual}", headers=gestor_hdrs)
    assert r_gestor.status_code == 200, r_gestor.text
    data = r_gestor.json()

    assert data["mes_ano"] == mes_atual
    assert "setores" in data
    assert isinstance(data["setores"], list)
    assert len(data["setores"]) >= 1

    first_setor = data["setores"][0]
    assert "departamento" in first_setor
    assert "creditos_minutos" in first_setor
    assert "debitos_minutos" in first_setor
    assert "saldo_liquido_minutos" in first_setor
    assert "total_colaboradores" in first_setor
    assert "colaboradores" in first_setor
    assert first_setor["total_colaboradores"] == len(first_setor["colaboradores"])
