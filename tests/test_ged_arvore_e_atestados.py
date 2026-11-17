import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_connection, init_db
from backend.domains.identidade import SecurityEngine


@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM detalhes_atestado;")
    c.execute("DELETE FROM ajustes WHERE tipo_ajuste = 'ABONO_ATESTADO';")
    c.execute("DELETE FROM documentos_prontuario;")
    c.execute("DELETE FROM equipes;")
    c.execute("DELETE FROM setores;")
    c.execute("DELETE FROM unidades;")
    c.execute("DELETE FROM usuarios WHERE colaborador_id >= 10;")
    c.execute("DELETE FROM colaboradores WHERE id >= 10;")
    conn.commit()
    conn.close()


def test_arvore_canonica_estrutura_correta():
    init_db()
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    user = c.fetchone()
    uid, tv = user[0], user[1]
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
    response = client.get("/api/documentos/arvore", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "arvore" in data
    assert len(data["arvore"]) >= 1
    unidade = data["arvore"][0]
    assert "nome" in unidade
    assert "setores" in unidade
    if len(unidade["setores"]) > 0:
        setor = unidade["setores"][0]
        assert "nome" in setor
        assert "colaboradores" in setor


def test_supervisor_nao_acessa_cid_nem_anexo_medico():
    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Cria colaborador liderado (ID 10) e supervisor (ID 11)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (10, 1, 11, 'Liderado Teste', '99988877711', 'MAT-LID-10', 'Atendente', 'Operações')
    """)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (11, 1, NULL, 'Supervisor Teste', '88877766622', 'MAT-SUP-11', 'Supervisor', 'Operações')
    """)
    c.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, token_version, ativo, criado_em)
        VALUES (11, 'supervisor.teste@empresa.com', 'hash', 'gestor', 1, 1, ?)
    """, (now_iso,))
    sup_user_id = c.lastrowid

    # 2. Insere atestado médico com CID e arquivo fictício para o liderado
    c.execute("""
        INSERT INTO documentos_prontuario (empresa_id, colaborador_id, categoria, titulo, arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes, hash_sha256, visivel_colaborador, criado_em)
        VALUES (1, 10, 'ATESTADO', 'Atestado Médico Gripal', 'storage/prontuario/atestado.pdf', 'atestado.pdf', 'application/pdf', 1024, 'abc123sha256', 1, ?)
    """, (now_iso,))
    doc_id = c.lastrowid

    c.execute("""
        INSERT INTO ajustes (colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, status, justificativa)
        VALUES (10, '2026-11-17', '08:00', 'ABONO_ATESTADO', 'PENDENTE', 'Atestado médico')
    """)
    ajuste_id = c.lastrowid

    c.execute("""
        INSERT INTO detalhes_atestado (ajuste_id, data_inicio, data_fim, horas_abono, cid, nome_medico, crm_medico, arquivo_id)
        VALUES (?, '2026-11-17', '2026-11-17', 0, 'J06.9', 'Dr. Silva', 'CRM/SP 12345', ?)
    """, (ajuste_id, doc_id))
    atestado_id = c.lastrowid
    conn.commit()
    conn.close()

    client = TestClient(app)
    token_sup = SecurityEngine.create_access_token({
        "sub": str(sup_user_id),
        "user_id": sup_user_id,
        "role": "gestor",
        "colaborador_id": 11,
        "empresa_id": 1,
        "tv": 1,
    })
    headers = {"Authorization": f"Bearer {token_sup}"}

    # 1. Consulta detalhe: Gestor deve receber CID mascarado/nulo sob LGPD Art. 11
    res_detalhe = client.get(f"/api/atestados/{atestado_id}", headers=headers)
    assert res_detalhe.status_code == 200
    detalhe_json = res_detalhe.json()
    assert detalhe_json.get("cid") is None, "Gestor operacional NÃO pode visualizar o código CID sob LGPD Art. 11"

    # 2. Tentativa de download do anexo médico pelo Gestor deve ser bloqueada (403 Forbidden)
    res_anexo = client.get(f"/api/atestados/{atestado_id}/anexo", headers=headers)
    assert res_anexo.status_code == 403, "Gestor operacional NÃO tem permissão para baixar anexo médico confidencial"


def test_aprovacao_atestado_restrita_ao_dp_e_abono_somente_apos_homologacao():
    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (20, 1, 21, 'Colab Ausente', '77766655533', 'MAT-AUS-20', 'Operador', 'Operações')
    """)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (21, 1, NULL, 'Supervisor Ops', '66655544422', 'MAT-SUP-21', 'Supervisor', 'Operações')
    """)
    c.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, token_version, ativo, criado_em)
        VALUES (21, 'supervisor.ops@empresa.com', 'hash', 'gestor', 1, 1, ?)
    """, (now_iso,))
    sup_user_id = c.lastrowid

    c.execute("""
        INSERT INTO documentos_prontuario (empresa_id, colaborador_id, categoria, titulo, arquivo_caminho, arquivo_nome, arquivo_mime, arquivo_bytes, hash_sha256, visivel_colaborador, criado_em)
        VALUES (1, 20, 'ATESTADO', 'Atestado Médico', 'storage/prontuario/atestado2.pdf', 'atestado2.pdf', 'application/pdf', 1024, 'sha256atestado', 1, ?)
    """, (now_iso,))
    doc_id = c.lastrowid

    c.execute("""
        INSERT INTO ajustes (colaborador_id, data_ajuste, hora_ajuste, tipo_ajuste, status, justificativa)
        VALUES (20, '2026-11-17', '08:00', 'ABONO_ATESTADO', 'PENDENTE', 'Atestado médico')
    """)
    ajuste_id = c.lastrowid

    c.execute("""
        INSERT INTO detalhes_atestado (ajuste_id, data_inicio, data_fim, horas_abono, cid, nome_medico, crm_medico, arquivo_id)
        VALUES (?, '2026-11-17', '2026-11-17', 0, 'Z76.2', 'Dra. Roberta', 'CRM/SP 98765', ?)
    """, (ajuste_id, doc_id))
    atestado_id = c.lastrowid
    conn.commit()
    conn.close()

    client = TestClient(app)
    token_sup = SecurityEngine.create_access_token({
        "sub": str(sup_user_id),
        "user_id": sup_user_id,
        "role": "gestor",
        "colaborador_id": 21,
        "empresa_id": 1,
        "tv": 1,
    })
    headers_sup = {"Authorization": f"Bearer {token_sup}"}

    # Supervisor tenta aprovar: DEVE ser rejeitado com 403 Forbidden (alçada exclusiva do DP/RH)
    res_sup_decisao = client.post(
        f"/api/atestados/{atestado_id}/decidir",
        json={"acao": "APROVAR", "justificativa_decisao": "Aprovado pelo supervisor"},
        headers=headers_sup,
    )
    assert res_sup_decisao.status_code == 403, "Aprovação de atestado médico com abono é de alçada exclusiva do DP/Admin"

    # DP/Admin aprova: DEVE ter sucesso 200
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    admin_row = c.fetchone()
    admin_uid, admin_tv = admin_row[0], admin_row[1]
    conn.close()

    token_admin = SecurityEngine.create_access_token({
        "sub": str(admin_uid),
        "user_id": admin_uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": admin_tv,
    })
    headers_admin = {"Authorization": f"Bearer {token_admin}"}

    res_admin_decisao = client.post(
        f"/api/atestados/{atestado_id}/decidir",
        json={"acao": "APROVAR", "justificativa_decisao": "Homologado pelo DP"},
        headers=headers_admin,
    )
    assert res_admin_decisao.status_code == 200
    assert res_admin_decisao.json()["status"] == "APROVADO"


def test_upload_atestado_meus_documentos_cria_pendencia_ptrp():
    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (30, 1, NULL, 'Colab Upload Teste', '33344455588', 'MAT-UPL-30', 'Analista', 'RH')
    """)
    c.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, token_version, ativo, criado_em)
        VALUES (30, 'colab.upload@empresa.com', 'hash', 'colaborador', 1, 1, ?)
    """, (now_iso,))
    user_id = c.lastrowid
    conn.commit()
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(user_id),
        "user_id": user_id,
        "role": "colaborador",
        "colaborador_id": 30,
        "empresa_id": 1,
        "tv": 1,
    })
    headers = {"Authorization": f"Bearer {token}"}

    pdf_dummy = b"%PDF-1.4\n%Atestado Teste Upload\n%%EOF"
    res = client.post(
        "/api/atestados",
        headers=headers,
        data={
            "data_inicio": "2026-11-20",
            "data_fim": "2026-11-20",
            "justificativa": "Consulta com clínico geral",
            "cid": "Z00.0",
            "nome_medico": "Dr. Fernando",
            "crm_medico": "CRM-SP 54321",
        },
        files={"arquivo": ("atestado_consulta.pdf", pdf_dummy, "application/pdf")},
    )
    assert res.status_code == 201
    payload = res.json()
    assert payload["status"] == "PENDENTE"
    assert payload["colaborador_id"] == 30
    assert payload["cid"] == "Z00.0"

