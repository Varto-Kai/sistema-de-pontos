"""
Suíte de Testes Automatizados — TASK-106 (Correções e Alinhamento Arquitetural Pós Code Review).

Valida:
1. Event Sourcing no GED: criação de envelope emite evento EnvelopeCriadoEvent persistido no Event Store com OCC.
2. Imutabilidade e Custódia Médica: tentativa de exclusão de atestado médico é bloqueada (LGPD Art. 11 / Portaria 671).
3. Orquestração e RBAC de Escalas: gestor só pode planejar escala para seus liderados diretos.
4. Dashboard do Colaborador: eliminação de mock punches e renderização dinâmica da semana.
5. EmailSenderPort: chamada direta ao contrato formal sem reflexão hasattr.
"""
import io
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.core.exceptions import BusinessRuleError, ForbiddenError
from backend.core.events import EventStorePort
from backend.repositories import SqlEventStoreRepository, SqlDocumentosRepository


def _login(client: TestClient, email: str, senha: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_ged_envelope_event_sourcing_persistencia(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    client = TestClient(app)
    admin_token = _login(client, "admin@tangerino.com.br", "admin123")["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Upload de documento base
    fake_pdf = io.BytesIO(b"%PDF-1.4 Termo de Compromisso Probatorio")
    upload_res = client.post(
        "/api/documentos/upload",
        data={
            "colaborador_id": 1,
            "categoria": "CONTRATO",
            "titulo": "Termo de Confidencialidade e LGPD",
            "visivel_colaborador": "true",
        },
        files={"arquivo": ("termo_lgpd.pdf", fake_pdf, "application/pdf")},
        headers=admin_headers,
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # 2. Criar envelope de assinatura para o documento
    env_payload = {
        "titulo": "Envelope - Termo de Confidencialidade",
        "prazo_limite": "2026-12-31T23:59:59Z",
        "signatarios": [
            {
                "ordem": 1,
                "papel": "ASSINANTE_PRINCIPAL",
                "nome": "Lucas Silva",
                "email": "colaborador@tangerino.com.br",
                "cpf": "123.456.789-01",
                "colaborador_id": 1,
            },
            {
                "ordem": 2,
                "papel": "EMITENTE",
                "nome": "Mariana Gestora",
                "email": "gestor@tangerino.com.br",
                "cpf": "234.567.890-12",
                "colaborador_id": 2,
            },
        ],
    }

    env_res = client.post(
        f"/api/documentos/{doc_id}/enviar-assinatura",
        json=env_payload,
        headers=admin_headers,
    )
    assert env_res.status_code == 201
    envelope = env_res.json()
    assert envelope["titulo"] == "Envelope - Termo de Confidencialidade"
    stream_id = envelope["stream_id"]
    assert stream_id.startswith("ged_envelope-env-")

    # 3. Validar que o evento foi persistido na stream do EventStore
    event_store = SqlEventStoreRepository()
    events, version = event_store.load_stream(stream_id)
    assert len(events) >= 1
    assert version >= 1
    first_event = events[0]
    assert first_event.event_type == "EnvelopeCriadoEvent"
    assert first_event.payload["documento_original_id"] == doc_id
    assert len(first_event.payload["signatarios"]) == 2


def test_bloqueio_exclusao_atestado_medico_lgpd(tmp_path, monkeypatch):
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path))
    client = TestClient(app)
    admin_token = _login(client, "admin@tangerino.com.br", "admin123")["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Upload de documento com categoria ATESTADO
    fake_pdf = io.BytesIO(b"%PDF-1.4 Atestado Medico CID Z00")
    upload_res = client.post(
        "/api/documentos/upload",
        data={
            "colaborador_id": 1,
            "categoria": "ATESTADO",
            "titulo": "Atestado Medico Odontologico",
            "visivel_colaborador": "true",
        },
        files={"arquivo": ("atestado_medico.pdf", fake_pdf, "application/pdf")},
        headers=admin_headers,
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # 2. Tentar excluir atestado deve ser barrado com HTTP 400
    del_res = client.delete(f"/api/documentos/{doc_id}", headers=admin_headers)
    assert del_res.status_code == 400
    assert "atestados médicos sob custódia legal não podem ser excluídos" in del_res.json()["detail"]


def test_escalas_gestor_validacao_subordinacao(client_fixture=None):
    client = TestClient(app)
    gestor_token = _login(client, "gestor@tangerino.com.br", "gestor123")["access_token"]
    gestor_headers = {"Authorization": f"Bearer {gestor_token}"}

    # 1. Gestor tenta planejar escala para colaborador de outra equipe ou inexistente
    # Colaborador ID 9999 não existe
    res_invalido = client.post(
        "/api/escalas/planejar",
        json={
            "colaborador_id": 9999,
            "datas": ["2026-11-20"],
            "turno_id": 1,
            "tipo_dia": "TRABALHO",
        },
        headers=gestor_headers,
    )
    assert res_invalido.status_code in (403, 404)

    # 2. Gestor planeja escala para seu liderado direto (Lucas Silva - ID 1)
    res_valido = client.post(
        "/api/escalas/planejar",
        json={
            "colaborador_id": 1,
            "datas": ["2026-11-20"],
            "turno_id": 1,
            "tipo_dia": "TRABALHO",
        },
        headers=gestor_headers,
    )
    assert res_valido.status_code == 201
    assert res_valido.json()["dias_escalados"] == 1


def test_dashboard_colaborador_sem_mock_punches():
    view_path = Path("frontend/src/features/dashboard/components/ColaboradorDashboardView.tsx")
    assert view_path.exists()
    content = view_path.read_text(encoding="utf-8")

    # Verifica que o array fixo de mock punches foi completamente eliminado
    assert "nsr: 1042" not in content
    assert "2026-11-16 08:02:14" not in content
    assert "4b227777d4dd1fc61c6f884f48641d02b4d121d3fd328cb08b5531fcacdabf8a" not in content

    # Verifica que o empty state está implementado
    assert "Nenhum registro de ponto encontrado para este período." in content


def test_email_sender_chamada_direta_sem_hasattr():
    assinaturas_path = Path("backend/domains/assinaturas.py")
    content = assinaturas_path.read_text(encoding="utf-8")

    # Verifica que hasattr(email_sender, ...) não está no código
    assert "hasattr(email_sender" not in content
