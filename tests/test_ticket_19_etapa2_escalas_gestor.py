import pytest
from fastapi.testclient import TestClient
from pathlib import Path
from backend.main import app
from reset_ambiente import reset_ambiente

@pytest.fixture(autouse=True)
def clean_db():
    reset_ambiente()
    yield
    reset_ambiente()

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def tokens(client):
    login_gestor = client.post("/api/auth/login", json={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    login_colab = client.post("/api/auth/login", json={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert login_gestor.status_code == 200
    assert login_colab.status_code == 200
    return {
        "gestor": login_gestor.json()["access_token"],
        "colab": login_colab.json()["access_token"],
        "colab_id": login_colab.json()["usuario"].get("colaborador_id", 1),
    }


def test_etapa2_gestor_cria_turno_com_quorum(client, tokens):
    """Valida que o gestor pode criar um novo turno definindo o quórum mínimo de operadores (TASK-098)."""
    payload = {
        "nome": "Turno Noite Suporte ISP",
        "horario_inicio": "18:00",
        "horario_fim": "02:00",
        "duracao_minutos": 480,
        "intervalo_minutos": 60,
        "quorum_minimo": 6,
        "cor_identificadora": "#8B5CF6",
        "ativo": 1
    }
    resp = client.post(
        "/api/escalas/turnos",
        json=payload,
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "turno_id" in data
    assert data["mensagem"] == "Turno e quórum salvos com sucesso"


def test_etapa2_colaborador_bloqueado_ao_criar_turno(client, tokens):
    """Garante que o colaborador comum recebe HTTP 403 ao tentar criar ou alterar turnos (RBAC)."""
    payload = {
        "nome": "Turno Ilegal",
        "horario_inicio": "08:00",
        "horario_fim": "17:00",
        "quorum_minimo": 2
    }
    resp = client.post(
        "/api/escalas/turnos",
        json=payload,
        headers={"Authorization": f"Bearer {tokens['colab']}"}
    )
    assert resp.status_code == 403


def test_etapa2_gestor_planeja_escala_equipe(client, tokens):
    """Valida que o gestor pode atribuir escala da equipe nos dias selecionados (TASK-098)."""
    colab_id = tokens["colab_id"]
    payload = {
        "colaborador_id": colab_id,
        "turno_id": 1,
        "datas": ["2026-11-23", "2026-11-24", "2026-11-25"],
        "tipo_dia": "TRABALHO"
    }
    resp = client.post(
        "/api/escalas/planejar",
        json=payload,
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["dias_escalados"] == 3
    assert "com sucesso" in data["mensagem"]


def test_etapa2_componentes_frontend_existem():
    """Valida a existência e integridade dos novos componentes do frontend da Etapa 2."""
    modal_turno = Path("frontend/src/features/escalas/components/NovoTurnoModal.tsx")
    modal_escala = Path("frontend/src/features/escalas/components/ElaborarEscalaModal.tsx")
    assert modal_turno.exists(), "NovoTurnoModal.tsx deve existir"
    assert modal_escala.exists(), "ElaborarEscalaModal.tsx deve existir"

    conteudo_turno = modal_turno.read_text(encoding="utf-8")
    assert "Quórum Mínimo do Time" in conteudo_turno
    assert "Pausa Intrajornada (CLT)" in conteudo_turno

    conteudo_escala = modal_escala.read_text(encoding="utf-8")
    assert "Elaborar Escala do Time" in conteudo_escala
    assert "Atribuir Escala da Equipe" in conteudo_escala
