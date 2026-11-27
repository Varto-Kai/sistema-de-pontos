import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from backend.main import app
from backend.database import get_connection

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def admin_headers(client):
    res = client.post("/api/auth/login", json={"email": "admin@kairos.com.br", "senha": "admin123"})
    assert res.status_code == 200, f"Falha no login admin: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def gestor_headers(client):
    res = client.post("/api/auth/login", json={"email": "gestor@kairos.com.br", "senha": "gestor123"})
    assert res.status_code == 200, f"Falha no login gestor: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def colab_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha no login colab: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(autouse=True)
def cleanup_folha_test_data():
    """Isolamento de dados para os testes de folha de pagamento."""
    mes_ano = "2026-11"
    with get_connection() as conn:
        conn.execute(text("DELETE FROM competencias WHERE mes_ano = :mes_ano"), {"mes_ano": mes_ano})
        conn.execute(text("DELETE FROM espelho_mensal WHERE mes_ano = :mes_ano"), {"mes_ano": mes_ano})
        conn.execute(text("DELETE FROM marcacoes WHERE nsr >= 999900"))
        conn.execute(text("DELETE FROM auditoria_lgpd WHERE tipo_recurso = 'EXPORTACAO_FOLHA_PAGAMENTO'"))
        conn.commit()

    yield

    with get_connection() as conn:
        conn.execute(text("DELETE FROM competencias WHERE mes_ano = :mes_ano"), {"mes_ano": mes_ano})
        conn.execute(text("DELETE FROM espelho_mensal WHERE mes_ano = :mes_ano"), {"mes_ano": mes_ano})
        conn.execute(text("DELETE FROM marcacoes WHERE nsr >= 999900"))
        conn.execute(text("DELETE FROM auditoria_lgpd WHERE tipo_recurso = 'EXPORTACAO_FOLHA_PAGAMENTO'"))
        conn.commit()


def test_bloqueio_exportacao_oficial_competencia_aberta_retorna_400(client, admin_headers):
    """
    Cenário 7.2 (spec.md) / FR-024:
    Dado uma competência ainda aberta, a exportação oficial deve ser recusada com HTTP 400
    e mensagem orientando o uso de previa=true.
    """
    res = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": False
    }, headers=admin_headers)

    assert res.status_code == 400, f"Esperava 400, obteve {res.status_code}: {res.text}"
    detail = res.json().get("detail", "")
    assert "Competência aberta" in detail
    assert "previa=true" in detail
    assert "fechadas" in detail


def test_sucesso_previa_competencia_aberta_retorna_200_com_flag_nao_oficial(client, admin_headers):
    """
    Cenário 7.2 (spec.md) / FR-024:
    Quando previa=True, a exportação para competência aberta deve ser autorizada,
    identificada explicitamente com oficial=False e aviso de prévia provisória.
    """
    res = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": True
    }, headers=admin_headers)

    assert res.status_code == 200, f"Esperava 200, obteve {res.status_code}: {res.text}"
    dados = res.json()
    assert dados["oficial"] is False
    assert "PRÉVIA PROVISÓRIA" in dados["aviso"]
    assert dados["competencia"] == "2026-11"
    assert "empresa" in dados
    assert "eventos" in dados


def test_rejeicao_422_quando_houver_evento_sem_rubrica_configurada(client, admin_headers):
    """
    Cenário 7.3 (spec.md) / FR-024:
    Se houver evento com valor apurado > 0 sem código de rubrica cadastrado na tabela rubricas_folha,
    a exportação deve ser recusada com HTTP 422 listando os eventos faltantes.
    """
    # 1. Inserir marcação gerando horas normais para o colaborador 1
    with get_connection() as conn:
        conn.execute(text("""
            INSERT INTO marcacoes (colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao, tipo_coletor, indicador_conexao, nsr, hash_sha256, hash_anterior)
            VALUES
            (1, '12345678901', '2026-11-03T08:00:00-03:00', '2026-11-03T08:00:00-03:00', '01', '0', 999901, 'dummyhash1', 'prev1'),
            (1, '12345678901', '2026-11-03T12:00:00-03:00', '2026-11-03T12:00:00-03:00', '01', '0', 999902, 'dummyhash2', 'prev2'),
            (1, '12345678901', '2026-11-03T13:00:00-03:00', '2026-11-03T13:00:00-03:00', '01', '0', 999903, 'dummyhash3', 'prev3'),
            (1, '12345678901', '2026-11-03T17:00:00-03:00', '2026-11-03T17:00:00-03:00', '01', '0', 999904, 'dummyhash4', 'prev4')
        """))
        # 2. Deletar a rubrica HORAS_NORMAIS para a empresa 1
        conn.execute(text("DELETE FROM rubricas_folha WHERE empresa_id = 1 AND tipo_evento = 'HORAS_NORMAIS'"))
        conn.commit()

    try:
        # Tentar exportar prévia
        res = client.post("/api/folha/exportar", json={
            "empresa_id": 1,
            "mes_ano": "2026-11",
            "previa": True
        }, headers=admin_headers)

        assert res.status_code == 422, f"Esperava 422 para rubrica faltante, obteve {res.status_code}: {res.text}"
        detail = res.json().get("detail", "")
        assert "Eventos sem rubrica configurada" in detail
        assert "HORAS_NORMAIS" in detail
        assert "Cadastre as rubricas antes de exportar" in detail
    finally:
        # Restaurar a rubrica deletada
        with get_connection() as conn:
            conn.execute(text("""
                INSERT INTO rubricas_folha (empresa_id, tipo_evento, codigo_rubrica, descricao)
                SELECT 1, 'HORAS_NORMAIS', '001', 'Horas Normais'
                WHERE NOT EXISTS (
                    SELECT 1 FROM rubricas_folha WHERE empresa_id = 1 AND tipo_evento = 'HORAS_NORMAIS'
                )
            """))
            conn.commit()


def test_exportacao_oficial_competencia_fechada_sucesso_200(client, admin_headers):
    """
    Cenário 7.1 (spec.md) / FR-024:
    Dado uma competência fechada com mapeamento completo de rubricas:
    - Retorna HTTP 200 com oficial=True e sem aviso provisório.
    - Payload estruturado contendo dados da empresa, competência, versão e eventos por colaborador.
    - Cada evento possui matrícula, colaborador_nome, cpf_mascarado, codigo_rubrica, descricao_rubrica, valor_minutos e horas_decimais.
    """
    # 1. Inserir batidas com horas extras para Victor Lacerda (ID 1)
    # Entrada 08:00, Saída Intervalo 12:00, Retorno 13:00, Saída 18:30 (9h30 trabalhadas -> 1h30 extra 50%)
    with get_connection() as conn:
        conn.execute(text("""
            INSERT INTO marcacoes (colaborador_id, cpf, data_hora_marcacao, data_hora_gravacao, tipo_coletor, indicador_conexao, nsr, hash_sha256, hash_anterior)
            VALUES
            (1, '12345678901', '2026-11-04T08:00:00-03:00', '2026-11-04T08:00:00-03:00', '01', '0', 999911, 'hash_extra_1', 'prevext1'),
            (1, '12345678901', '2026-11-04T12:00:00-03:00', '2026-11-04T12:00:00-03:00', '01', '0', 999912, 'hash_extra_2', 'prevext2'),
            (1, '12345678901', '2026-11-04T13:00:00-03:00', '2026-11-04T13:00:00-03:00', '01', '0', 999913, 'hash_extra_3', 'prevext3'),
            (1, '12345678901', '2026-11-04T18:30:00-03:00', '2026-11-04T18:30:00-03:00', '01', '0', 999914, 'hash_extra_4', 'prevext4')
        """))
        conn.commit()

    # 2. Fechar formalmente a competência
    res_close = client.post("/api/competencias/2026-11/fechar", headers=admin_headers)
    assert res_close.status_code == 200, f"Falha ao fechar competência: {res_close.text}"

    # 3. Exportar folha oficial (previa=False)
    res = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": False
    }, headers=admin_headers)

    assert res.status_code == 200, f"Esperava 200, obteve {res.status_code}: {res.text}"
    folha = res.json()

    # Validações estruturais do payload
    assert folha["oficial"] is True
    assert folha.get("aviso") is None
    assert folha["competencia"] == "2026-11"
    assert folha["versao"] >= 1
    assert "empresa" in folha
    assert folha["empresa"]["cnpj"] == "12.345.678/0001-90"
    assert len(folha["eventos"]) > 0

    # Validar evento de horas normais e/ou horas extras de Victor (MAT-1001)
    eventos_victor = [e for e in folha["eventos"] if e["matricula"] == "MAT-1001"]
    assert len(eventos_victor) > 0, "Deveria conter eventos para Victor Lacerda"

    for ev in eventos_victor:
        assert "matricula" in ev
        assert "colaborador_nome" in ev
        assert "cpf_mascarado" in ev
        assert "codigo_rubrica" in ev
        assert "descricao_rubrica" in ev
        assert "valor_minutos" in ev
        assert "horas_decimais" in ev
        assert ev["cpf_mascarado"] != "12345678901", "CPF deve estar mascarado"
        assert "***" in ev["cpf_mascarado"]
        assert ev["horas_decimais"] == round(ev["valor_minutos"] / 60.0, 2)

    # Verificar que rubricas padrões estão presentes
    codigos_presentes = [e["codigo_rubrica"] for e in eventos_victor]
    assert "001" in codigos_presentes  # Horas Normais


def test_rbac_apenas_admin_e_gestor_podem_exportar(client, admin_headers, gestor_headers, colab_headers):
    """
    RBAC:
    - Admin: Acesso permitido.
    - Gestor: Acesso permitido.
    - Colaborador: HTTP 403 Forbidden.
    """
    # 1. Colaborador tenta exportar prévia -> 403
    res_colab = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": True
    }, headers=colab_headers)
    assert res_colab.status_code == 403

    # 2. Gestor tenta exportar prévia -> 200
    res_gestor = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": True
    }, headers=gestor_headers)
    assert res_gestor.status_code == 200

    # 3. Admin tenta exportar prévia -> 200
    res_admin = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": True
    }, headers=admin_headers)
    assert res_admin.status_code == 200


def test_auditoria_lgpd_registra_exportacao_de_folha(client, admin_headers):
    """
    Auditoria LGPD / FR-025:
    Toda exportação de folha deve gerar um registro imutável em auditoria_lgpd
    com tipo_recurso = 'EXPORTACAO_FOLHA_PAGAMENTO'.
    """
    res = client.post("/api/folha/exportar", json={
        "empresa_id": 1,
        "mes_ano": "2026-11",
        "previa": True
    }, headers=admin_headers)
    assert res.status_code == 200

    with get_connection() as conn:
        audit = conn.execute(
            text("""
                SELECT * FROM auditoria_lgpd
                WHERE tipo_recurso = 'EXPORTACAO_FOLHA_PAGAMENTO'
                ORDER BY id DESC LIMIT 1
            """)
        ).mappings().first()

    assert audit is not None, "Registro de auditoria LGPD não foi encontrado"
    assert audit["tipo_recurso"] == "EXPORTACAO_FOLHA_PAGAMENTO"
    assert "2026-11" in (audit["detalhes"] or "") or "2026-11" in (audit["recurso_id"] or "")


def test_exportacao_folha_via_metodo_get_query_params(client, admin_headers):
    """
    Compatibilidade: GET /api/folha/exportar?empresa_id=1&mes_ano=2026-11&previa=true
    deve funcionar de forma idêntica ao POST.
    """
    res = client.get("/api/folha/exportar?empresa_id=1&mes_ano=2026-11&previa=true", headers=admin_headers)
    assert res.status_code == 200
    dados = res.json()
    assert dados["oficial"] is False
    assert dados["competencia"] == "2026-11"
    assert "eventos" in dados
