import sqlite3
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection
from backend.portaria671 import Portaria671AFD

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def admin_headers(client):
    res = client.post("/api/auth/login", json={"email": "admin@tangerino.com.br", "senha": "admin123"})
    assert res.status_code == 200, f"Falha no login admin: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def gestor_headers(client):
    res = client.post("/api/auth/login", json={"email": "gestor@tangerino.com.br", "senha": "gestor123"})
    assert res.status_code == 200, f"Falha no login gestor: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def colab_headers(client):
    res = client.post("/api/auth/login", json={"email": "colaborador@tangerino.com.br", "senha": "colab123"})
    assert res.status_code == 200, f"Falha no login colab: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_verificar_integridade_cadeia_valida_e_endpoint(client, admin_headers, gestor_headers, colab_headers):
    """
    Cenário 4.4 / FR-018:
    A base atual íntegra deve retornar status INTEGRO, total de marcações e sem inconsistências.
    Tanto Admin quanto Gestor devem conseguir consultar.
    """
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
    resultado = Portaria671AFD.verificar_integridade_cadeia(conn)
    conn.close()

    assert resultado["status"] == "INTEGRO"
    assert resultado["total_marcacoes"] > 0
    assert resultado["primeiro_nsr_afetado"] is None
    assert len(resultado["inconsistencias"]) == 0

    # Testar via API (Admin)
    res_admin = client.get("/api/fiscal/verificar-integridade", headers=admin_headers)
    assert res_admin.status_code == 200, f"Erro admin: {res_admin.text}"
    data_admin = res_admin.json()
    assert data_admin["status"] == "INTEGRO"
    assert data_admin["total_marcacoes"] == resultado["total_marcacoes"]

    # Testar via API (Gestor)
    res_gestor = client.get("/api/fiscal/verificar-integridade", headers=gestor_headers)
    assert res_gestor.status_code == 200, f"Erro gestor: {res_gestor.text}"
    assert res_gestor.json()["status"] == "INTEGRO"


def test_verificar_integridade_rbac_bloqueia_colaborador(client, colab_headers):
    """
    RBAC: Colaborador comum não pode acessar o endpoint de auditoria fiscal.
    """
    res = client.get("/api/fiscal/verificar-integridade", headers=colab_headers)
    assert res.status_code == 403


def test_verificar_integridade_detecta_lacuna_nsr():
    """
    Cenário 4.4: Se houver lacuna na sequência de NSR, o verificador deve acusar INCONSISTENTE
    e indicar o primeiro NSR afetado sem alterar nenhum registro.
    """
    # Criar conexão em memória simulando adulteração
    mem_conn = sqlite3.connect(":memory:")
    mem_conn.row_factory = sqlite3.Row
    c = mem_conn.cursor()
    c.execute("""
    CREATE TABLE marcacoes (
        id INTEGER PRIMARY KEY,
        nsr INTEGER,
        colaborador_id INTEGER,
        cpf TEXT,
        data_hora_marcacao TEXT,
        data_hora_gravacao TEXT,
        tipo_coletor TEXT,
        indicador_conexao TEXT,
        hash_sha256 TEXT,
        hash_anterior TEXT
    )
    """)

    # NSR 1
    h1 = Portaria671AFD.calcular_hash_registro_tipo_7(1, "2026-11-01T08:00:00-03:00", "12345678901", "2026-11-01T08:00:00-03:00", "02", "0", Portaria671AFD.GENESIS_HASH)
    c.execute("INSERT INTO marcacoes VALUES (1, 1, 1, '12345678901', '2026-11-01T08:00:00-03:00', '2026-11-01T08:00:00-03:00', '02', '0', ?, ?)", (h1, Portaria671AFD.GENESIS_HASH))

    # NSR 3 (pulou o NSR 2!)
    h3 = Portaria671AFD.calcular_hash_registro_tipo_7(3, "2026-11-01T12:00:00-03:00", "12345678901", "2026-11-01T12:00:00-03:00", "02", "0", h1)
    c.execute("INSERT INTO marcacoes VALUES (2, 3, 1, '12345678901', '2026-11-01T12:00:00-03:00', '2026-11-01T12:00:00-03:00', '02', '0', ?, ?)", (h3, h1))

    res = Portaria671AFD.verificar_integridade_cadeia(mem_conn)
    assert res["status"] == "INCONSISTENTE"
    assert res["primeiro_nsr_afetado"] == 3
    assert any("Quebra de sequência" in inc or "Lacuna" in inc for inc in res["inconsistencias"])
    mem_conn.close()


def test_verificar_integridade_detecta_adulteracao_hash():
    """
    Cenário 4.4: Se um registro tiver seu conteúdo adulterado (ex: data alterada após cálculo),
    o hash SHA-256 não baterá no recálculo.
    """
    mem_conn = sqlite3.connect(":memory:")
    mem_conn.row_factory = sqlite3.Row
    c = mem_conn.cursor()
    c.execute("""
    CREATE TABLE marcacoes (
        id INTEGER PRIMARY KEY,
        nsr INTEGER,
        colaborador_id INTEGER,
        cpf TEXT,
        data_hora_marcacao TEXT,
        data_hora_gravacao TEXT,
        tipo_coletor TEXT,
        indicador_conexao TEXT,
        hash_sha256 TEXT,
        hash_anterior TEXT
    )
    """)

    # NSR 1 com hash válido
    h1 = Portaria671AFD.calcular_hash_registro_tipo_7(1, "2026-11-01T08:00:00-03:00", "12345678901", "2026-11-01T08:00:00-03:00", "02", "0", Portaria671AFD.GENESIS_HASH)
    c.execute("INSERT INTO marcacoes VALUES (1, 1, 1, '12345678901', '2026-11-01T08:00:00-03:00', '2026-11-01T08:00:00-03:00', '02', '0', ?, ?)", (h1, Portaria671AFD.GENESIS_HASH))

    # NSR 2 com hash falsificado (gravado difere do calculado)
    c.execute("INSERT INTO marcacoes VALUES (2, 2, 1, '12345678901', '2026-11-01T12:00:00-03:00', '2026-11-01T12:00:00-03:00', '02', '0', 'deadbeef'*8, ?)", (h1,))

    res = Portaria671AFD.verificar_integridade_cadeia(mem_conn)
    assert res["status"] == "INCONSISTENTE"
    assert res["primeiro_nsr_afetado"] == 2
    assert any("Adulteração detectada" in inc or "hash recalculado" in inc for inc in res["inconsistencias"])
    mem_conn.close()


def test_verificar_integridade_detecta_quebra_de_encadeamento():
    """
    Cenário 4.4: Se o hash_anterior do registro N não coincidir com hash_sha256 do registro N-1.
    """
    mem_conn = sqlite3.connect(":memory:")
    mem_conn.row_factory = sqlite3.Row
    c = mem_conn.cursor()
    c.execute("""
    CREATE TABLE marcacoes (
        id INTEGER PRIMARY KEY,
        nsr INTEGER,
        colaborador_id INTEGER,
        cpf TEXT,
        data_hora_marcacao TEXT,
        data_hora_gravacao TEXT,
        tipo_coletor TEXT,
        indicador_conexao TEXT,
        hash_sha256 TEXT,
        hash_anterior TEXT
    )
    """)

    h1 = Portaria671AFD.calcular_hash_registro_tipo_7(1, "2026-11-01T08:00:00-03:00", "12345678901", "2026-11-01T08:00:00-03:00", "02", "0", Portaria671AFD.GENESIS_HASH)
    c.execute("INSERT INTO marcacoes VALUES (1, 1, 1, '12345678901', '2026-11-01T08:00:00-03:00', '2026-11-01T08:00:00-03:00', '02', '0', ?, ?)", (h1, Portaria671AFD.GENESIS_HASH))

    # NSR 2 com hash_anterior falso
    hash_falso = "f" * 64
    h2 = Portaria671AFD.calcular_hash_registro_tipo_7(2, "2026-11-01T12:00:00-03:00", "12345678901", "2026-11-01T12:00:00-03:00", "02", "0", hash_falso)
    c.execute("INSERT INTO marcacoes VALUES (2, 2, 1, '12345678901', '2026-11-01T12:00:00-03:00', '2026-11-01T12:00:00-03:00', '02', '0', ?, ?)", (h2, hash_falso))

    res = Portaria671AFD.verificar_integridade_cadeia(mem_conn)
    assert res["status"] == "INCONSISTENTE"
    assert res["primeiro_nsr_afetado"] == 2
    assert any("Quebra de encadeamento" in inc for inc in res["inconsistencias"])
    mem_conn.close()


def test_geracao_afd_oficial_com_filtros_e_sem_ajustes_manuais(client, admin_headers, colab_headers):
    """
    Cenário 4.1 / FR-015:
    Endpoint GET /api/fiscal/afd:
    - Retorna texto puro padronizado com cabeçalho Tipo 1, registros Tipo 7 e trailer Tipo 9.
    - Suporta filtros opcionais de data_inicio e data_fim.
    - REGRA CRÍTICA: marcações manuais incluídas em 'ajustes' NUNCA entram no AFD.
    """
    # 1. Inserir um ajuste manual no PTRP para teste
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
    c.execute("SELECT colaborador_id FROM marcacoes LIMIT 1")
    colab_id = c.fetchone()["colaborador_id"]
    c.execute("""
    INSERT INTO ajustes (colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, justificativa, status, aprovado_por)
    VALUES (?, '2026-11-15', '09:00', 'INCLUSAO_PONTO', 'Esqueceu de bater o ponto na volta do almoço', 'APROVADO', 'Gestor Teste')
    """, (colab_id,))
    ajuste_id = c.lastrowid
    conn.commit()
    conn.close()

    try:
        # 2. Requisitar AFD com filtro de período
        res = client.get("/api/fiscal/afd?data_inicio=2026-11-01&data_fim=2026-11-30", headers=admin_headers)
        assert res.status_code == 200, f"Erro AFD: {res.text}"
        assert "text/plain" in res.headers["content-type"]
        conteudo = res.text
        linhas = [l for l in conteudo.splitlines() if l.strip()]

        assert len(linhas) >= 3, "AFD deve ter no mínimo cabeçalho, 1 registro e trailer"

        # Registro Tipo 1 (Cabeçalho)
        cabecalho = linhas[0]
        assert cabecalho.startswith("00000000011"), "Cabeçalho deve iniciar com NSR 000000000 e Tipo 1"
        assert "REPP-" in cabecalho, "Cabeçalho deve conter registro do REP-P"

        # Registros Tipo 7 (Marcações)
        registros_7 = [l for l in linhas[1:-1] if l[9] == "7"]
        assert len(registros_7) > 0, "Deve conter registros Tipo 7"
        for r7 in registros_7:
            assert len(r7) == 137, f"Registro tipo 7 deve ter 137 caracteres. Tem {len(r7)}: '{r7}'"
            assert r7[9] == "7"

        # Registro Tipo 9 (Trailer)
        trailer = linhas[-1]
        assert trailer.startswith("9999999999"), "Trailer deve iniciar com 9999999999"
        total_tipo_7_trailer = int(trailer[10:19])
        assert total_tipo_7_trailer == len(registros_7)

        # Verificar que a inclusão manual NÃO está no AFD
        assert "Esqueceu de bater o ponto" not in conteudo
        # O totalizador de tipo 7 do trailer é estritamente igual aos registros REP-P
    finally:
        # Limpar o ajuste de teste
        conn = get_connection()
        c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
        c.execute("DELETE FROM ajustes WHERE id = ?", (ajuste_id,))
        conn.commit()
        conn.close()


def test_geracao_aej_oficial_com_marcacoes_originais_e_incluidas(client, admin_headers, colab_headers):
    """
    Cenário 4.2 / FR-016:
    Endpoint GET /api/fiscal/aej:
    - Retorna estrutura oficial do AEJ contemplando empregador, colaboradores, horários contratuais.
    - Marcações originais do REP-P com hash e NSR.
    - Marcações incluídas pelo gestor no PTRP com tipo: INCLUSAO_GESTOR, autor e justificativa.
    - Ausências / abonos com justificativa e atestado.
    - Totais apurados da jornada de cada colaborador no período.
    """
    # 1. Inserir marcação incluída pelo gestor e um abono
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
    c.execute("SELECT colaborador_id FROM marcacoes LIMIT 1")
    colab_id = c.fetchone()["colaborador_id"]

    c.execute("""
    INSERT INTO ajustes (colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, justificativa, status, aprovado_por)
    VALUES (?, '2026-11-16', '14:00', 'INCLUSAO_PONTO', 'Inclusão manual autorizada por atraso de transporte', 'APROVADO', 'Mariana Gestora')
    """, (colab_id,))
    ajuste_inclusao_id = c.lastrowid

    c.execute("""
    INSERT INTO ajustes (colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, justificativa, motivo_legal, anexo_nome, status, aprovado_por)
    VALUES (?, '2026-11-17', '00:00', 'ABONO_ATESTADO', 'Consulta médica comprovada', 'Atestado Médico CID-10', 'atestado_1711.pdf', 'APROVADO', 'Mariana Gestora')
    """, (colab_id,))
    ajuste_abono_id = c.lastrowid
    conn.commit()
    conn.close()

    try:
        res = client.get("/api/fiscal/aej?mes_ano=2026-11", headers=admin_headers)
        assert res.status_code == 200, f"Erro AEJ: {res.text}"
        data = res.json()

        assert "versao_layout" in data
        assert "empregador" in data
        assert "cnpj" in data["empregador"]
        assert "colaboradores" in data
        assert len(data["colaboradores"]) > 0

        # Encontrar o colaborador com ajustes
        colab_dados = next(c for c in data["colaboradores"] if c["id"] == colab_id)

        # 1. Horários contratuais de escala
        assert "horario_contratual" in colab_dados
        hc = colab_dados["horario_contratual"]
        assert "horario_entrada" in hc
        assert "jornada_diaria_minutos" in hc

        # 2. Marcações originais REP-P
        assert "marcacoes_rep_p" in colab_dados
        assert len(colab_dados["marcacoes_rep_p"]) > 0
        m0 = colab_dados["marcacoes_rep_p"][0]
        assert "nsr" in m0
        assert "hash_sha256" in m0

        # 3. Marcações incluídas pelo gestor no PTRP com tipo: INCLUSAO_GESTOR
        assert "marcacoes_incluidas_ptrp" in colab_dados
        inc = next((i for i in colab_dados["marcacoes_incluidas_ptrp"] if i["id"] == ajuste_inclusao_id), None)
        assert inc is not None, "Ajuste de inclusão deve constar no AEJ"
        assert inc["tipo"] == "INCLUSAO_GESTOR"
        assert inc["autor"] == "Mariana Gestora"
        assert inc["justificativa"] == "Inclusão manual autorizada por atraso de transporte"

        # 4. Ausências e abonos justificados
        assert "ausencias_abonos" in colab_dados
        abono = next((a for a in colab_dados["ausencias_abonos"] if a["id"] == ajuste_abono_id), None)
        assert abono is not None, "Abono deve constar no AEJ"
        assert abono["tipo_ajuste"] == "ABONO_ATESTADO"
        assert "atestado_1711.pdf" in abono["anexo_nome"]

        # 5. Totais apurados da jornada
        assert "totais_apurados" in colab_dados
        tot = colab_dados["totais_apurados"]
        assert "trabalhado_minutos" in tot
        assert "he_50_minutos" in tot
        assert "faltas_dias" in tot
    finally:
        conn = get_connection()
        c = conn.cursor()
    c.execute("SELECT COUNT(*) as total FROM marcacoes")
    if c.fetchone()["total"] == 0:
        client.post("/api/ponto/registrar", json={"senha": "colab123", "tipo_coletor": "01"}, headers=colab_headers)
        c.execute("DELETE FROM ajustes WHERE id IN (?, ?)", (ajuste_inclusao_id, ajuste_abono_id))
        conn.commit()
        conn.close()
