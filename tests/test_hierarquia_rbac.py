import pytest
from datetime import datetime
from backend.database import get_connection, init_db
from backend.repositories.shared_queries import listar_liderados_gestor_sql


@pytest.fixture(autouse=True)
def setup_test_db():
    init_db()
    conn = get_connection()
    c = conn.cursor()
    # Limpa estruturas de teste
    c.execute("DELETE FROM equipes;")
    c.execute("DELETE FROM setores;")
    c.execute("DELETE FROM unidades;")
    conn.commit()
    conn.close()


def test_migracao_cria_unidade_setor_e_equipes_padrao():
    init_db()
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM unidades;")
    total_unidades = c.fetchone()[0]
    assert total_unidades >= 1, "Deve criar pelo menos a Unidade Matriz"

    c.execute("SELECT COUNT(*) FROM setores;")
    total_setores = c.fetchone()[0]
    assert total_setores >= 1, "Deve criar setores a partir dos departamentos preexistentes"

    c.execute("SELECT COUNT(*) FROM equipes;")
    total_equipes = c.fetchone()[0]
    assert total_equipes >= 1, "Deve criar equipes padrão vinculadas aos setores"
    conn.close()


def test_resolucao_escopo_gerente_setor_vs_supervisor_vs_admin():
    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Unidade
    c.execute("INSERT INTO unidades (empresa_id, nome, codigo, cidade, estado, ativo, criado_em) VALUES (1, 'Filial SP', 'SP01', 'São Paulo', 'SP', 1, ?)", (now_iso,))
    unidade_id = c.lastrowid

    # 2. Setor Operações
    c.execute("INSERT INTO setores (unidade_id, nome, codigo, ativo, criado_em) VALUES (?, 'Operações', 'OPS', 1, ?)", (unidade_id, now_iso))
    setor_ops_id = c.lastrowid

    # 3. Setor TI
    c.execute("INSERT INTO setores (unidade_id, nome, codigo, ativo, criado_em) VALUES (?, 'Tecnologia', 'TI', 1, ?)", (unidade_id, now_iso))
    setor_ti_id = c.lastrowid

    # 4. Equipes em Operações (Equipe Alfa e Equipe Beta)
    c.execute("INSERT INTO equipes (setor_id, nome, codigo, ativo, criado_em) VALUES (?, 'Equipe Alfa', 'ALFA', 1, ?)", (setor_ops_id, now_iso))
    equipe_alfa_id = c.lastrowid

    c.execute("INSERT INTO equipes (setor_id, nome, codigo, ativo, criado_em) VALUES (?, 'Equipe Beta', 'BETA', 1, ?)", (setor_ops_id, now_iso))
    equipe_beta_id = c.lastrowid

    # 5. Colaboradores:
    # - Gerente de Operações (gerente_ops)
    c.execute("""
        INSERT INTO colaboradores (empresa_id, nome, cpf, matricula, cargo, departamento, unidade_id, setor_id, equipe_id)
        VALUES (1, 'Gerente Carlos', '11122233344', 'MAT-GER-01', 'Gerente de Operações', 'Operações', ?, ?, NULL)
    """, (unidade_id, setor_ops_id))
    gerente_ops_id = c.lastrowid
    c.execute("UPDATE setores SET gerente_colaborador_id = ? WHERE id = ?", (gerente_ops_id, setor_ops_id))

    # - Supervisor de Alfa (sup_alfa)
    c.execute("""
        INSERT INTO colaboradores (empresa_id, nome, cpf, matricula, cargo, departamento, unidade_id, setor_id, equipe_id)
        VALUES (1, 'Supervisor Bruno', '22233344455', 'MAT-SUP-01', 'Supervisor de Atendimento', 'Operações', ?, ?, ?)
    """, (unidade_id, setor_ops_id, equipe_alfa_id))
    sup_alfa_id = c.lastrowid
    c.execute("UPDATE equipes SET supervisor_colaborador_id = ? WHERE id = ?", (sup_alfa_id, equipe_alfa_id))

    # - Operador 1 em Alfa
    c.execute("""
        INSERT INTO colaboradores (empresa_id, nome, cpf, matricula, cargo, departamento, unidade_id, setor_id, equipe_id)
        VALUES (1, 'Operador Ana', '33344455566', 'MAT-OP-01', 'Operador de Suporte', 'Operações', ?, ?, ?)
    """, (unidade_id, setor_ops_id, equipe_alfa_id))
    op_ana_id = c.lastrowid

    # - Operador 2 em Beta
    c.execute("""
        INSERT INTO colaboradores (empresa_id, nome, cpf, matricula, cargo, departamento, unidade_id, setor_id, equipe_id)
        VALUES (1, 'Operador Daniel', '44455566677', 'MAT-OP-02', 'Operador de Suporte', 'Operações', ?, ?, ?)
    """, (unidade_id, setor_ops_id, equipe_beta_id))
    op_daniel_id = c.lastrowid

    # - Desenvolvedor em TI
    c.execute("""
        INSERT INTO colaboradores (empresa_id, nome, cpf, matricula, cargo, departamento, unidade_id, setor_id, equipe_id)
        VALUES (1, 'Dev Eduardo', '55566677788', 'MAT-DEV-01', 'Desenvolvedor', 'Tecnologia', ?, ?, NULL)
    """, (unidade_id, setor_ti_id))
    dev_eduardo_id = c.lastrowid

    conn.commit()

    # Validações de Escopo:
    # 1. Admin enxerga todos (5 colaboradores criados + qualquer seed)
    liderados_admin = listar_liderados_gestor_sql(conn, role="admin", colaborador_id=None)
    admin_ids = {c["id"] for c in liderados_admin}
    assert {gerente_ops_id, sup_alfa_id, op_ana_id, op_daniel_id, dev_eduardo_id}.issubset(admin_ids)

    # 2. Gerente de Operações enxerga todos os membros de todas as equipes de Operações (Gerente, Supervisor, Ana, Daniel), mas NÃO o dev de TI
    liderados_gerente = listar_liderados_gestor_sql(conn, role="gestor", colaborador_id=gerente_ops_id)
    gerente_view_ids = {c["id"] for c in liderados_gerente}
    assert sup_alfa_id in gerente_view_ids, "Gerente deve ver o Supervisor de Alfa"
    assert op_ana_id in gerente_view_ids, "Gerente deve ver Ana (Equipe Alfa)"
    assert op_daniel_id in gerente_view_ids, "Gerente deve ver Daniel (Equipe Beta)"
    assert dev_eduardo_id not in gerente_view_ids, "Gerente de Operações NÃO deve ver Desenvolvedor de TI"

    # 3. Supervisor de Alfa enxerga apenas sua equipe (ele mesmo e Ana), NÃO enxergando Daniel (Equipe Beta) nem TI
    liderados_sup = listar_liderados_gestor_sql(conn, role="gestor", colaborador_id=sup_alfa_id)
    sup_view_ids = {c["id"] for c in liderados_sup}
    assert op_ana_id in sup_view_ids, "Supervisor de Alfa deve ver Ana"
    assert op_daniel_id not in sup_view_ids, "Supervisor de Alfa NÃO deve ver Daniel da Equipe Beta"
    assert dev_eduardo_id not in sup_view_ids, "Supervisor de Alfa NÃO deve ver Dev de TI"

    conn.close()


def test_endpoint_organograma_estrutura():
    from fastapi.testclient import TestClient
    from backend.main import app
    from backend.domains.identidade import SecurityEngine
    from backend.database import get_connection, init_db

    init_db()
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
    response = client.get("/api/organograma/estrutura", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "unidades" in data
    assert "setores" in data
    assert "equipes" in data
    assert len(data["unidades"]) >= 1

