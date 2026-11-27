import re
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import engine, get_connection
from backend.calculation_engine import CalculationEngine
from backend.domains import identidade, rep_p, clt, ptrp, fiscal
from backend.routers import auth_lgpd, rep_p as router_rep_p, ptrp as router_ptrp, fiscal as router_fiscal


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def colab_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_task_035_postgresql_and_sqlalchemy_engine_active():
    """
    TASK-035 / TASK-154 (ADR-001 / ADR-008):
    Verifica que a camada de persistência utiliza SQLAlchemy Engine conectada ao PostgreSQL >= 16.
    """
    assert engine is not None
    assert engine.dialect.name == "postgresql"
    from sqlalchemy import text
    with get_connection() as conn:
        row = conn.execute(text("SELECT version() AS ver")).mappings().first()
        assert row is not None
        match = re.search(r"PostgreSQL\s+(\d+)", row["ver"])
        assert match is not None, f"Versão PostgreSQL não identificada: {row['ver']}"
        assert int(match.group(1)) >= 16


def test_task_036_modular_monolith_domains_and_routers_separation():
    """
    TASK-036 (ADR-002):
    Verifica a separação arquitetural nos 5 domínios de negócio e nos routers FastAPI,
    e que backend/main.py atua apenas como entrypoint enxuto (< 100 linhas).
    """
    assert hasattr(identidade, "autenticar_usuario")
    assert hasattr(rep_p, "registrar_ponto_online")
    assert hasattr(clt, "apurar_tratamento_mensal")
    assert hasattr(ptrp, "processar_decisao_ajuste")
    assert hasattr(fiscal, "gerar_afd_fiscal_dominio")

    assert auth_lgpd.router is not None
    assert router_rep_p.router is not None
    assert router_ptrp.router is not None
    assert router_fiscal.router is not None

    with open("backend/main.py", "r", encoding="utf-8") as f:
        linhas = f.readlines()
    assert len(linhas) < 100, f"backend/main.py deveria ter < 100 linhas após extração modular, possui {len(linhas)}"


def test_task_037_strict_jwt_rejects_unauthenticated_requests_401(client):
    """
    TASK-037 (H1 Cenário 1.5):
    Requisições sem cabeçalho Authorization devem ser recusadas com HTTP 401
    (sem fallback silencioso para Admin).
    """
    res_colabs = client.get("/api/colaboradores")
    assert res_colabs.status_code == 401

    res_me = client.get("/api/auth/me")
    assert res_me.status_code == 401

    res_ponto = client.post("/api/ponto/registrar", json={"senha": "colab123"})
    assert res_ponto.status_code == 401


def test_task_037_status_dia_free_of_legacy_blocking_flags(client, colab_headers):
    """
    TASK-037 (Premissas da Spec):
    GET /api/ponto/status-dia/{id} não deve conter 'limite_atingido' nem 'exige_justificativa'.
    """
    res = client.get("/api/ponto/status-dia/1", headers=colab_headers)
    assert res.status_code == 200
    data = res.json()
    assert "limite_atingido" not in data
    assert "exige_justificativa" not in data.get("proxima_etapa", {})


def test_task_038_marcacao_impar_nao_gera_atraso_nem_debito_banco():
    """
    TASK-038 (Seção 4 da Spec):
    Dia com número ímpar de batidas sinaliza MARCACAO_IMPAR e NÃO gera atraso definitivo
    nem débito em banco de horas até regularização.
    """
    colab = {
        "id": 1,
        "nome": "Victor Lacerda",
        "jornada_diaria_minutos": 480,
        "escala_tipo": "5x2",
        "horario_entrada": "08:00",
        "horario_saida_intervalo": "12:00",
        "horario_retorno_intervalo": "13:00",
        "horario_saida": "17:00",
        "banco_horas_ativo": 1
    }

    # 3 batidas (esqueceu de bater a saída final das 17:00)
    apurado = CalculationEngine.apurar_dia(
        colaborador=colab,
        data_str="2026-11-04",
        marcacoes_dia=[
            "2026-11-04T08:00:00-03:00",
            "2026-11-04T12:00:00-03:00",
            "2026-11-04T13:00:00-03:00"
        ]
    )

    assert any("MARCACAO_IMPAR" in inc for inc in apurado["inconsistencias"])
    assert apurado["atrasos_minutos"] == 0
    assert apurado["saldo_banco_minutos"] == 0


def test_task_038_jornada_noturna_4_batidas_com_intervalo_apos_meia_noite():
    """
    TASK-038 (H3 Cenário 3.8 / FR-014):
    Turno noturno com 4 batidas onde o intervalo ocorre após a meia-noite (01:00–02:00 e saída 05:00)
    deve consolidar todas as 4 batidas na data de início do turno (2026-11-03), sem deixar batidas órfãs em 2026-11-04.
    """
    colab = {
        "id": 3,
        "nome": "Carlos Rocha",
        "jornada_diaria_minutos": 360,
        "escala_tipo": "5x2",
        "horario_entrada": "22:00",
        "horario_saida_intervalo": "01:00",
        "horario_retorno_intervalo": "02:00",
        "horario_saida": "05:00"
    }
    marcacoes = [
        "2026-11-03T22:00:00-03:00",
        "2026-11-04T01:00:00-03:00",
        "2026-11-04T02:00:00-03:00",
        "2026-11-04T05:00:00-03:00",
    ]

    agrupadas = CalculationEngine.agrupar_marcacoes_por_jornada(marcacoes, colab)
    assert len(agrupadas.get("2026-11-03", [])) == 4
    assert len(agrupadas.get("2026-11-04", [])) == 0

    dias = CalculationEngine.apurar_periodo(
        colaborador=colab,
        data_inicio="2026-11-03",
        data_fim="2026-11-04",
        marcacoes=marcacoes
    )
    dia_03 = next(d for d in dias if d["data"] == "2026-11-03")
    dia_04 = next(d for d in dias if d["data"] == "2026-11-04")
    assert len(dia_03["batidas"]) == 4
    assert dia_03["total_trabalhado_minutos"] == 360
    assert dia_04["eh_falta"] is False


def test_task_038_fuso_horario_utc_normalizado_sem_falso_clock_drift_e_alerta_24h(client, colab_headers):
    """
    TASK-038 (H2 Cenários 2.3 e 2.4):
    1. Timestamp enviado em UTC ('Z') correspondente ao horário atual do servidor (-03:00) é convertido
       corretamente sem disparar falso positivo de DESVIO_RELOGIO_DETECTADO.
    2. Batida offline sincronizada após mais de 24h registra aviso simples 'PENDENCIA_OFFLINE_24H'.
    """
    agora_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ontem_30h_atras = (datetime.now() - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%S-03:00")

    key_utc = f"TESTE_T09_UTC_{uuid.uuid4()}"
    key_24h = f"TESTE_T09_24H_{uuid.uuid4()}"

    res = client.post("/api/ponto/sincronizar", json={
        "batidas": [
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": agora_utc,
                "marcador_monotonico": "100",
                "idempotency_key": key_utc
            },
            {
                "senha": "colab123",
                "tipo_coletor": "01",
                "indicador_conexao": "1",
                "data_hora_marcacao": ontem_30h_atras,
                "marcador_monotonico": "50",
                "idempotency_key": key_24h
            }
        ]
    }, headers=colab_headers)

    assert res.status_code == 200
    resultados = res.json()["resultados"]
    # O item com marcador_monotonico '50' (30h atrás) vem primeiro na ordenação
    res_24h = resultados[0]
    res_utc = resultados[1]

    assert "PENDENCIA_OFFLINE_24H" in (res_24h.get("alerta_auditoria") or "")
    assert "DESVIO_RELOGIO_DETECTADO" not in (res_utc.get("alerta_auditoria") or "")

