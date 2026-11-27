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

@pytest.fixture
def colab2_headers(client):
    res = client.post("/api/auth/login", json={"email": "carlos@kairos.com.br", "senha": "carlos123"})
    assert res.status_code == 200, f"Falha no login colab 2: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(autouse=True)
def cleanup_competencias_e_ajustes():
    """Garante isolamento dos testes de competências e ajustes."""
    yield
    with get_connection() as conn:
        conn.execute(text("DELETE FROM competencias WHERE mes_ano IN ('2026-11', '2026-12')"))
        conn.execute(text("DELETE FROM ajustes WHERE justificativa LIKE '%TESTE_TICKET_06%'"))
        conn.execute(text("DELETE FROM espelho_mensal WHERE mes_ano IN ('2026-11', '2026-12')"))
        conn.commit()


def test_solicitacao_ajuste_sem_justificativa_rejeita_422(client, colab_headers):
    """
    FR-019 / Cenário 5.4:
    A justificativa é OBRIGATÓRIA.
    Se for vazia, nula, em branco ou omitida, deve recusar com HTTP 422 Unprocessable Entity.
    """
    # 1. Justificativa string vazia
    res = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-05",
        "hora_ajuste": "13:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": ""
    }, headers=colab_headers)
    assert res.status_code == 422, f"Esperava 422 para justificativa vazia, obteve: {res.status_code}"

    # 2. Justificativa contendo apenas espaços
    res = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-05",
        "hora_ajuste": "13:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "     "
    }, headers=colab_headers)
    assert res.status_code == 422, f"Esperava 422 para justificativa com espaços, obteve: {res.status_code}"

    # 3. Justificativa ausente no payload
    res = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-05",
        "hora_ajuste": "13:00",
        "tipo_ajuste": "INCLUSAO_PONTO"
    }, headers=colab_headers)
    assert res.status_code == 422, f"Esperava 422 para justificativa ausente, obteve: {res.status_code}"

    # 4. Tipo de ajuste inválido
    res = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-05",
        "hora_ajuste": "13:00",
        "tipo_ajuste": "TIPO_INEXISTENTE",
        "justificativa": "TESTE_TICKET_06 Justificativa válida"
    }, headers=colab_headers)
    assert res.status_code == 422, f"Esperava 422 para tipo de ajuste inválido, obteve: {res.status_code}"


def test_fluxo_solicitacao_ajuste_colaborador_pendente_e_aprovacao_gestor(client, colab_headers, gestor_headers):
    """
    FR-020, FR-021 / Cenário 5.1, 5.5:
    Colaborador solicita ajuste com justificativa válida -> estado inicial PENDENTE.
    Gestor avalia via POST /api/ajustes/{id}/aprovar -> estado APROVADO com autor, data e auditoria.
    """
    # 1. Colaborador solicita inclusão de marcação esquecida
    res_solic = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-06",
        "hora_ajuste": "13:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "TESTE_TICKET_06 Esquecimento de registro no retorno do almoço",
        "motivo_legal": "Esquecimento com ciência da chefia"
    }, headers=colab_headers)
    assert res_solic.status_code == 200, f"Erro ao solicitar ajuste: {res_solic.text}"
    dados_solic = res_solic.json()
    assert dados_solic["sucesso"] is True
    ajuste_id = dados_solic.get("ajuste_id")

    with get_connection() as conn:
        if not ajuste_id:
            row = conn.execute(
                text("SELECT id FROM ajustes WHERE justificativa LIKE '%TESTE_TICKET_06%' ORDER BY id DESC LIMIT 1")
            ).mappings().first()
            assert row is not None, "Registro de ajuste não foi encontrado no banco"
            ajuste_id = row["id"]

        aj_db = conn.execute(
            text("SELECT * FROM ajustes WHERE id = :ajuste_id"),
            {"ajuste_id": ajuste_id},
        ).mappings().first()
        assert aj_db is not None
        assert aj_db["status"] == "PENDENTE", f"Estado inicial deveria ser PENDENTE, foi: {aj_db['status']}"
        assert aj_db["colaborador_id"] == 1

    # 2. Gestor aprova a solicitação
    res_aprov = client.post(f"/api/ajustes/{ajuste_id}/aprovar", json={
        "justificativa": "Aprovado conforme verificação com a equipe"
    }, headers=gestor_headers)
    assert res_aprov.status_code == 200, f"Erro na aprovação do gestor: {res_aprov.text}"
    dados_aprov = res_aprov.json()
    assert dados_aprov["sucesso"] is True

    # 3. Verificar no banco os registros de auditoria
    with get_connection() as conn:
        aj_atualizado = dict(
            conn.execute(
                text("SELECT * FROM ajustes WHERE id = :ajuste_id"),
                {"ajuste_id": ajuste_id},
            ).mappings().first()
        )

    assert aj_atualizado["status"] == "APROVADO"
    assert aj_atualizado["aprovador_usuario_id"] is not None
    assert aj_atualizado["data_aprovacao"] is not None
    assert "GESTOR" in aj_atualizado["aprovado_por"].upper() or "Mariana" in aj_atualizado["aprovado_por"]


def test_fechamento_competencia_por_gestor_ou_admin(client, colab_headers, gestor_headers, admin_headers):
    """
    FR-017 / Cenário 4.3:
    Endpoint POST /api/competencias/{mes_ano}/fechar fecha a competência.
    Colaborador comum não tem permissão (HTTP 403).
    Gestor e Admin têm permissão (HTTP 200).
    """
    # 1. Colaborador tenta fechar competência -> 403 Forbidden
    res_colab = client.post("/api/competencias/2026-11/fechar", headers=colab_headers)
    assert res_colab.status_code == 403, f"Colaborador não deveria poder fechar competência! {res_colab.status_code}"

    # 2. Gestor fecha a competência -> 200 OK
    res_gestor = client.post("/api/competencias/2026-11/fechar", headers=gestor_headers)
    assert res_gestor.status_code == 200, f"Gestor deveria fechar competência: {res_gestor.text}"
    dados = res_gestor.json()
    assert dados["sucesso"] is True
    assert dados["status"] == "FECHADO"

    # Verificar no banco
    with get_connection() as conn:
        comp = conn.execute(
            text("SELECT * FROM competencias WHERE mes_ano = '2026-11'")
        ).mappings().first()
    assert comp is not None
    assert comp["status"] == "FECHADO"
    assert comp["versao_atual"] == 1


def test_bloqueio_ajuste_e_aprovacao_em_competencia_fechada(client, admin_headers, colab_headers, gestor_headers):
    """
    FR-019 / Cenário 5.4:
    Qualquer tentativa de solicitar ou aprovar ajuste em uma competência no estado FECHADO
    deve ser RECUSADA com HTTP 400 informando exatamente:
    'Competência fechada. Para realizar ajustes, realize a reabertura formal da competência.'
    """
    # 1. Criar um ajuste PENDENTE para 2026-11 antes do fechamento
    res_solic = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-08",
        "hora_ajuste": "08:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "TESTE_TICKET_06 Batida antes do fechamento"
    }, headers=colab_headers)
    assert res_solic.status_code == 200
    ajuste_id = res_solic.json().get("ajuste_id")

    # 2. Admin fecha a competência 2026-11
    res_fechar = client.post("/api/competencias/2026-11/fechar", headers=admin_headers)
    assert res_fechar.status_code == 200

    # 3. Colaborador tenta solicitar ajuste em competência fechada -> HTTP 400
    res_bloqueio_solic = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-09",
        "hora_ajuste": "17:00",
        "tipo_ajuste": "INCLUSAO_PONTO",
        "justificativa": "TESTE_TICKET_06 Tentativa em competência fechada"
    }, headers=colab_headers)
    assert res_bloqueio_solic.status_code == 400
    assert "Competência fechada. Para realizar ajustes, realize a reabertura formal da competência." in res_bloqueio_solic.json()["detail"]

    # 4. Gestor tenta aprovar o ajuste que estava pendente na competência fechada -> HTTP 400
    res_bloqueio_aprov = client.post(f"/api/ajustes/{ajuste_id}/aprovar", json={
        "justificativa": "Tentando aprovar mesmo fechada"
    }, headers=gestor_headers)
    assert res_bloqueio_aprov.status_code == 400
    assert "Competência fechada. Para realizar ajustes, realize a reabertura formal da competência." in res_bloqueio_aprov.json()["detail"]


def test_reabertura_competencia_com_versionamento_imutavel(client, admin_headers, gestor_headers, colab_headers):
    """
    FR-017 / Cenário 4.3:
    Reabertura formal da competência (RBAC: exclusivo admin).
    Gera nova versão do espelho (incrementa versão, ex: v1 -> v2).
    A versão anterior permanece imutável no histórico.
    Após a reabertura, novos ajustes são aceitos e podem ser aprovados.
    """
    # 1. Fechar a competência 2026-11 na versão 1
    client.post("/api/competencias/2026-11/fechar", headers=admin_headers)

    # 2. Gestor tenta reabrir -> HTTP 403 (exclusivo admin)
    res_gestor = client.post("/api/competencias/2026-11/reabrir", json={
        "motivo": "Gestor tentando reabrir"
    }, headers=gestor_headers)
    assert res_gestor.status_code == 403, f"Gestor não pode reabrir competência: {res_gestor.status_code}"

    # 3. Admin reabre formalmente a competência
    res_reabrir = client.post("/api/competencias/2026-11/reabrir", json={
        "motivo": "Reabertura para inclusão de atestado médico esquecido"
    }, headers=admin_headers)
    assert res_reabrir.status_code == 200, f"Admin deveria conseguir reabrir: {res_reabrir.text}"
    dados_reabertura = res_reabrir.json()
    assert dados_reabertura["sucesso"] is True
    assert dados_reabertura["status"] == "ABERTO"
    assert dados_reabertura["nova_versao"] == 2

    # 4. Verificar banco: competência está ABERTO com versao_atual = 2
    with get_connection() as conn:
        comp = conn.execute(
            text("SELECT * FROM competencias WHERE mes_ano = '2026-11'")
        ).mappings().first()
        assert comp["status"] == "ABERTO"
        assert comp["versao_atual"] == 2
        assert comp["reaberto_por"] is not None
        assert "atestado" in comp["motivo_reabertura"].lower()

        v1_rows = conn.execute(
            text("SELECT * FROM espelho_mensal WHERE mes_ano = '2026-11' AND versao = 1")
        ).mappings().all()
        assert len(v1_rows) > 0, "A versão 1 histórica do espelho deve ser mantida imutável no banco"

    # 5. Agora com competência ABERTA na v2, colaborador consegue solicitar ajuste e gestor aprova!
    res_novo_ajuste = client.post("/api/ajustes", json={
        "data_ajuste": "2026-11-10",
        "hora_ajuste": "08:00",
        "tipo_ajuste": "ABONO_ATESTADO",
        "justificativa": "TESTE_TICKET_06 Atestado odontológico entregue após reabertura",
        "motivo_legal": "CID K08.1 Atestado homologado",
        "anexo_nome": "atestado_odonto.pdf"
    }, headers=colab_headers)
    assert res_novo_ajuste.status_code == 200
    novo_ajuste_id = res_novo_ajuste.json().get("ajuste_id")

    res_aprov2 = client.post(f"/api/ajustes/{novo_ajuste_id}/aprovar", json={
        "justificativa": "Abono odontológico deferido"
    }, headers=gestor_headers)
    assert res_aprov2.status_code == 200


def test_assinatura_eletronica_espelho_competencia_fechada(client, admin_headers, colab_headers, colab2_headers):
    """
    FR-017 / Cenário 4.3:
    Assinatura eletrônica do espelho pelo colaborador.
    - Rejeita assinatura se competência estiver aberta (HTTP 400).
    - Colaborador não pode assinar espelho de outro colaborador (HTTP 403).
    - Quando fechada, colaborador assina seu próprio espelho com carimbo de data/hora, IP e hash SHA-256.
    """
    # 1. Tentar assinar com competência aberta -> HTTP 400
    res_aberta = client.post("/api/espelho/assinar", json={
        "colaborador_id": 1,
        "mes_ano": "2026-12"
    }, headers=colab_headers)
    assert res_aberta.status_code == 400, f"Deveria recusar assinatura de competência aberta: {res_aberta.status_code}"

    # 2. Fechar a competência 2026-12
    res_fechar = client.post("/api/competencias/2026-12/fechar", headers=admin_headers)
    assert res_fechar.status_code == 200

    # 3. Colaborador tenta assinar o espelho de outro colaborador (Carlos, ID 3) -> HTTP 403
    res_outrem = client.post("/api/espelho/assinar", json={
        "colaborador_id": 3,
        "mes_ano": "2026-12"
    }, headers=colab_headers)
    assert res_outrem.status_code == 403, f"Colaborador não pode assinar espelho alheio: {res_outrem.status_code}"

    # 4. Colaborador assina o próprio espelho
    res_assina = client.post("/api/espelho/assinar", json={
        "colaborador_id": 1,
        "mes_ano": "2026-12"
    }, headers=colab_headers)
    assert res_assina.status_code == 200, f"Falha na assinatura do espelho: {res_assina.text}"
    dados_assina = res_assina.json()
    assert dados_assina["sucesso"] is True

    # 5. Conferir persistência no banco de dados
    with get_connection() as conn:
        espelho = dict(
            conn.execute(
                text("""
                    SELECT * FROM espelho_mensal
                    WHERE colaborador_id = 1 AND mes_ano = '2026-12'
                    ORDER BY versao DESC LIMIT 1
                """)
            ).mappings().first()
        )

    assert espelho["assinado_colaborador"] == 1
    assert espelho["data_assinatura"] is not None
    assert espelho["ip_assinatura"] is not None
    assert espelho["hash_integridade_espelho"] is not None
    assert len(espelho["hash_integridade_espelho"]) == 64 # SHA-256 hex digest

