import pytest
from datetime import date, datetime, timedelta
from backend.database import get_connection, init_db
from backend.adapters.email_sender import ConsoleEmailSenderAdapter
from backend.domains.ferias import (
    enriquecer_periodo_aquisitivo,
    executar_regua_notificacoes_ferias_dominio,
)
from backend.repositories.sql_ferias import SqlFeriasRepository


@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM ferias_notificacoes_enviadas;")
    c.execute("DELETE FROM solicitacoes_ferias;")
    c.execute("DELETE FROM periodos_aquisitivos;")
    conn.commit()
    conn.close()


def test_classificacao_faixas_urgencia_ferias():
    hoje = date(2026, 11, 17)

    # 1. Normal (> 90 dias)
    p_normal = {
        "dias_direito": 30, "dias_gozados": 0, "dias_vendidos": 0,
        "data_limite_concessao": (hoje + timedelta(days=120)).isoformat(),
    }
    res_normal = enriquecer_periodo_aquisitivo(p_normal, ref_date=hoje)
    assert res_normal["alerta_nivel"] == "REGULAR"

    # 2. Média Urgência (61 a 90 dias)
    p_90 = {
        "dias_direito": 30, "dias_gozados": 0, "dias_vendidos": 0,
        "data_limite_concessao": (hoje + timedelta(days=75)).isoformat(),
    }
    res_90 = enriquecer_periodo_aquisitivo(p_90, ref_date=hoje)
    assert res_90["alerta_nivel"] == "MEDIA_URGENCIA_90_DIAS"

    # 3. Urgente (31 a 60 dias)
    p_60 = {
        "dias_direito": 30, "dias_gozados": 0, "dias_vendidos": 0,
        "data_limite_concessao": (hoje + timedelta(days=45)).isoformat(),
    }
    res_60 = enriquecer_periodo_aquisitivo(p_60, ref_date=hoje)
    assert res_60["alerta_nivel"] == "URGENTE_60_DIAS"

    # 4. Crítico (<= 30 dias)
    p_30 = {
        "dias_direito": 30, "dias_gozados": 0, "dias_vendidos": 0,
        "data_limite_concessao": (hoje + timedelta(days=20)).isoformat(),
    }
    res_30 = enriquecer_periodo_aquisitivo(p_30, ref_date=hoje)
    assert res_30["alerta_nivel"] == "CRITICO_30_DIAS"
    assert res_30["alerta_dobro_clt"] is True


def test_supressao_notificacao_quando_saldo_zerado():
    hoje = date(2026, 11, 17)
    # Período com 30 dias de direito, mas com 30 dias já em solicitação pendente/aprovada
    p_zerado = {
        "dias_direito": 30, "dias_gozados": 0, "dias_vendidos": 0,
        "data_limite_concessao": (hoje + timedelta(days=25)).isoformat(),
    }
    solicitacoes = [{"status": "PENDENTE_GESTOR", "dias_solicitados": 30, "dias_abono": 0}]
    res = enriquecer_periodo_aquisitivo(p_zerado, solicitacoes_ativas=solicitacoes, ref_date=hoje)
    assert res["saldo_disponivel"] == 0
    assert res.get("notificacao_suprimida") is True


def test_disparo_notificacoes_ferias_idempotencia():
    hoje = date(2026, 11, 17)
    conn = get_connection()
    c = conn.cursor()
    # Cria colaborador com gestor e e-mail
    c.execute("""
        INSERT INTO colaboradores (empresa_id, gestor_id, nome, cpf, matricula, email, cargo, departamento)
        VALUES (1, 1, 'Lucas Férias', '12398745600', 'MAT-VAC-01', 'lucas.ferias@teste.com', 'Analista', 'Operações')
    """)
    colab_id = c.lastrowid

    # Cria período aquisitivo a 25 dias do limite (Crítico 30d)
    limite = (hoje + timedelta(days=25)).isoformat()
    c.execute("""
        INSERT INTO periodos_aquisitivos (colaborador_id, inicio_periodo, fim_periodo, data_limite_concessao, status, dias_direito, dias_gozados, dias_vendidos)
        VALUES (?, '2025-01-01', '2025-12-31', ?, 'CONCLUIDO', 30, 0, 0)
    """, (colab_id, limite))
    periodo_id = c.lastrowid
    conn.commit()
    conn.close()

    email_sender = ConsoleEmailSenderAdapter()
    repo = SqlFeriasRepository()

    # 1º disparo: deve disparar para colaborador e gestor
    resultado1 = executar_regua_notificacoes_ferias_dominio(
        ref_date=hoje,
        email_sender=email_sender,
        repo=repo,
    )
    assert resultado1["total_notificados"] >= 1
    # Verifica envio em sent_emails
    assert len(email_sender.sent_emails) >= 2  # 1 para colaborador + 1 para gestor

    # 2º disparo no mesmo dia: DEVE ser idempotente e não reenviar nenhum e-mail
    total_emails_antes = len(email_sender.sent_emails)
    resultado2 = executar_regua_notificacoes_ferias_dominio(
        ref_date=hoje,
        email_sender=email_sender,
        repo=repo,
    )
    assert resultado2["total_notificados"] == 0
    assert len(email_sender.sent_emails) == total_emails_antes, "Não deve enviar e-mails duplicados para o mesmo marco"


def test_endpoint_executar_regua_ferias():
    from fastapi.testclient import TestClient
    from backend.main import app
    from backend.domains.identidade import SecurityEngine

    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    user = c.fetchone()
    uid = user[0]
    tv = user[1]
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(uid),
        "user_id": uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": tv,
    })
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/ferias/notificacoes/executar-regua", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["sucesso"] is True
    assert "total_notificados" in data
