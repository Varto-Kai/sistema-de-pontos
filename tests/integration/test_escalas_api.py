"""
Testes de Integração da API de Escalas Operacionais, Plantões e Trocas (TASK-085).
Verifica endpoints REST, RBAC, Concorrência Otimista (OCC / HTTP 409),
projeções CQRS, integração com Event Store e Cláusula Pétrea de Coleta Livre (Portaria 671/2021).
"""
import pytest
from datetime import datetime, date, timedelta
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import get_connection
from backend.repositories.sql_event_store import SqlEventStoreRepository
from reset_ambiente import reset_ambiente


@pytest.fixture(autouse=True)
def clean_db():
    reset_ambiente()
    yield
    reset_ambiente()


def _obter_tokens(client: TestClient) -> dict[str, str]:
    """Helper para obter tokens JWT dos diferentes perfis de usuário."""
    login_admin = client.post("/api/auth/login", json={"email": "admin@kairos.com.br", "senha": "admin123"})
    login_gestor = client.post("/api/auth/login", json={"email": "gestor@kairos.com.br", "senha": "gestor123"})
    login_colab = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    
    assert login_admin.status_code == 200
    assert login_gestor.status_code == 200
    assert login_colab.status_code == 200

    return {
        "admin": login_admin.json()["access_token"],
        "gestor": login_gestor.json()["access_token"],
        "colab": login_colab.json()["access_token"],
        "colab_id": login_colab.json()["usuario"].get("colaborador_id", 1),
    }


def test_01_listar_turnos_e_textos_legais():
    client = TestClient(app)
    tokens = _obter_tokens(client)

    # 1. Listar turnos
    res_turnos = client.get("/api/escalas/turnos", headers={"Authorization": f"Bearer {tokens['colab']}"})
    assert res_turnos.status_code == 200
    turnos = res_turnos.json()
    assert len(turnos) >= 3
    nomes_turnos = [t["nome"] for t in turnos]
    assert "Manhã" in nomes_turnos
    assert "Tarde" in nomes_turnos
    assert "Noite / Madrugada" in nomes_turnos

    # 2. Base de textos legais para tooltips
    res_legais = client.get("/api/escalas/textos-legais", headers={"Authorization": f"Bearer {tokens['colab']}"})
    assert res_legais.status_code == 200
    legais = res_legais.json()
    assert "CLT_ART_386_MULHERES" in legais
    assert "LEI_10101_DOMINGOS_HOMEM" in legais
    assert "OJ_410_TST_6_DIAS_CONSECUTIVOS" in legais
    assert "CLT_ART_66_INTERJORNADA_11H" in legais


def test_02_heatmap_mensal_estrutura_e_quoruns():
    client = TestClient(app)
    tokens = _obter_tokens(client)

    res = client.get("/api/escalas/heatmap?mes_ano=2026-11", headers={"Authorization": f"Bearer {tokens['gestor']}"})
    assert res.status_code == 200
    data = res.json()
    assert data["mes_ano"] == "2026-11"
    assert data["total_dias"] == 30
    assert len(data["dias"]) == 30

    primeiro_dia = data["dias"][0]
    assert primeiro_dia["data"] == "2026-11-01"
    assert "turnos" in primeiro_dia
    assert len(primeiro_dia["turnos"]) >= 3
    for t in primeiro_dia["turnos"]:
        assert "minimo_operacional" in t
        assert "total_escalado" in t
        assert "status_quorum" in t
        assert t["status_quorum"] in ("OK", "ATENCAO", "CRITICO")


def test_03_substitutos_elegiveis_ranking_e_regras_clt():
    client = TestClient(app)
    tokens = _obter_tokens(client)

    # Buscar substitutos para domingo 2026-11-15 no turno da Manhã (id=1)
    # Solicitante é o colaborador 1
    res = client.get(
        "/api/escalas/substitutos-elegiveis?colaborador_solicitante_id=1&data=2026-11-15&turno_id=1",
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["data"] == "2026-11-15"
    assert "candidatos" in data
    assert len(data["candidatos"]) >= 1

    # Verificar que o solicitante (ID 1) não está na lista de substitutos
    ids_candidatos = [c["colaborador_id"] for c in data["candidatos"]]
    assert 1 not in ids_candidatos

    for cand in data["candidatos"]:
        assert "elegivel" in cand
        assert "motivos_ineligibilidade" in cand
        if cand["elegivel"]:
            assert "dia_sugerido_folga_compensatoria" in cand


def test_04_solicitacao_escala_submissao_rbac_e_concorrencia():
    client = TestClient(app)
    tokens = _obter_tokens(client)
    colab_id = tokens["colab_id"]

    # 1. Colaborador tenta submeter para OUTRO colaborador -> 403 Forbidden
    res_bloq = client.post(
        "/api/escalas/solicitacoes",
        json={
            "colaborador_id": colab_id + 999,
            "data_original": "2026-11-20",
            "turno_id": 1,
            "tipo_solicitacao": "PERMUTA",
            "motivo": "Compromisso pessoal",
        },
        headers={"Authorization": f"Bearer {tokens['colab']}"}
    )
    assert res_bloq.status_code == 403

    # 2. Colaborador submete para si mesmo -> 201 Created
    res_ok = client.post(
        "/api/escalas/solicitacoes",
        json={
            "colaborador_id": colab_id,
            "data_original": "2026-11-20",
            "turno_id": 1,
            "tipo_solicitacao": "PERMUTA",
            "motivo": "Consulta médica",
            "antecedencia_horas": 48,
        },
        headers={"Authorization": f"Bearer {tokens['colab']}"}
    )
    assert res_ok.status_code == 201
    solic_data = res_ok.json()
    solic_id = solic_data["solicitacao_id"]
    assert solic_data["status"] == "PENDENTE"

    # Verificar persistência no Event Store
    es_repo = SqlEventStoreRepository()
    events, ver = es_repo.load_stream(f"solicitacao-{solic_id}")
    assert len(events) == 1
    assert events[0].event_type == "SolicitacaoEscalaSubmetida"
    assert events[0].payload["colaborador_id"] == colab_id

    # 3. Colaborador comum tenta homologar -> 403 Forbidden
    res_nao_gestor = client.post(
        f"/api/escalas/solicitacoes/{solic_id}/homologar",
        json={
            "status": "APROVADA",
            "substituto_id": 2,
            "expected_version": 1,
        },
        headers={"Authorization": f"Bearer {tokens['colab']}"}
    )
    assert res_nao_gestor.status_code == 403

    # 4. Homologação com versão concorrente divergente -> 409 Conflict
    res_conflito = client.post(
        f"/api/escalas/solicitacoes/{solic_id}/homologar",
        json={
            "status": "APROVADA",
            "substituto_id": 2,
            "data_folga_compensatoria": "2026-11-21",
            "expected_version": 999,  # Versão propositalmente errada
        },
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert res_conflito.status_code == 409

    # 5. Homologação com sucesso pelo Gestor -> 200 OK
    res_homolog = client.post(
        f"/api/escalas/solicitacoes/{solic_id}/homologar",
        json={
            "status": "APROVADA",
            "substituto_id": 2,
            "data_folga_compensatoria": "2026-11-21",
            "justificativa_supervisor": "Permuta autorizada conforme acordo interno.",
            "expected_version": 1,
        },
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert res_homolog.status_code == 200
    assert res_homolog.json()["status"] == "APROVADO"

    # Verificar que o Event Store da solicitação recebeu SolicitacaoEscalaHomologada
    events_solic, _ = es_repo.load_stream(f"solicitacao-{solic_id}")
    assert len(events_solic) == 2
    assert events_solic[1].event_type == "SolicitacaoEscalaHomologada"

    # Verificar que a escala do Substituto (ID 2) recebeu o plantão e a folga compensatória
    events_sub, _ = es_repo.load_stream("escala-2")
    assert any(e.event_type == "EscalaDiariaAtribuida" for e in events_sub)
    assert any(e.event_type == "FolgaCompensatoriaAgendada" for e in events_sub)

    # Verificar que a escala do Solicitante recebeu a liberação
    events_req, _ = es_repo.load_stream(f"escala-{colab_id}")
    assert any(e.event_type == "EscalaDiariaAtribuida" for e in events_req)


def test_05_alocacao_emergencial_gestor():
    client = TestClient(app)
    tokens = _obter_tokens(client)

    res = client.post(
        "/api/escalas/emergencia/alocar",
        json={
            "colaborador_id": 2,
            "data": "2026-11-25",
            "turno_id": 3,  # Noite / Madrugada
            "motivo": "Rompimento de fibra óptica troncal na região norte",
            "data_folga_compensatoria": "2026-11-26",
        },
        headers={"Authorization": f"Bearer {tokens['gestor']}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["sucesso"] is True
    assert data["colaborador_id"] == 2

    # Verificar Event Store
    es_repo = SqlEventStoreRepository()
    events, _ = es_repo.load_stream("escala-2")
    assert any(e.event_type == "PlantaoEmergencialAlocado" for e in events)
    assert any(e.event_type == "FolgaCompensatoriaAgendada" for e in events)


def test_06_coleta_livre_em_folga_compensatoria_portaria_671():
    """
    Cláusula Pétrea de Coleta Livre (Portaria MTP 671/2021 & TASK-085):
    Quando o colaborador comparece e marca ponto em dia agendado como FOLGA_COMPENSATORIA,
    o REP-P NUNCA rejeita a marcação (HTTP 200), grava NSR e SHA-256 e emite passivamente
    o alerta 'BATIDA_EM_FOLGA_COMPENSATORIA' e o evento de invalidação na stream do colaborador.
    """
    client = TestClient(app)
    tokens = _obter_tokens(client)

    # Inserir previamente uma FOLGA_COMPENSATORIA na tabela escalas_planejadas para o Colaborador 1 na data de hoje
    from sqlalchemy import text
    data_folga = datetime.now().strftime("%Y-%m-%d")
    with get_connection() as conn:
        conn.execute(
            text("""
                INSERT INTO escalas_planejadas (
                    colaborador_id, turno_id, data, inicio_previsto, fim_previsto,
                    tipo_dia, origem_escala, stream_version, publicada, atualizado_em
                ) VALUES (1, 1, :data_folga, '08:00:00', '17:00:00', 'FOLGA_COMPENSATORIA', 'SUBSTITUICAO', 1, 1, '2026-11-01 10:00:00')
            """),
            {"data_folga": data_folga},
        )
        conn.commit()

    # Colaborador bate ponto no dia da folga compensatória
    payload_ponto = {
        "colaborador_id": 1,
        "senha": "colab123",
        "tipo_coletor": "02",
        "data_hora_marcacao": f"{data_folga}T08:00:00",
        "idempotency_key": "test-punch-folga-compensatoria-001"
    }

    res_ponto = client.post(
        "/api/ponto/registrar",
        json=payload_ponto,
        headers={"Authorization": f"Bearer {tokens['colab']}"}
    )

    # 1. Deve retornar HTTP 200 (Coleta livre e irrestrita inviolável)
    assert res_ponto.status_code == 200, f"Falha no registro: {res_ponto.text}"
    ponto_json = res_ponto.json()
    assert ponto_json["sucesso"] is True
    assert "comprovante" in ponto_json
    assert ponto_json["comprovante"]["nsr"] >= 1

    # 2. Alerta de auditoria deve sinalizar a batida em folga compensatória passivamente
    alerta = ponto_json.get("alerta_auditoria") or ""
    assert "BATIDA_EM_FOLGA_COMPENSATORIA" in alerta

    # 3. Stream do colaborador no Event Store deve registrar o evento de invalidação
    es_repo = SqlEventStoreRepository()
    events, _ = es_repo.load_stream("escala-1")
    tipos_eventos = [e.event_type for e in events]
    assert "FolgaCompensatoriaInvalidadaPorComparecimento" in tipos_eventos
