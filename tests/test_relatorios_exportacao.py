import io
import pytest
from datetime import datetime
import openpyxl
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
    c.execute("DELETE FROM ajustes;")
    c.execute("DELETE FROM marcacoes;")
    c.execute("DELETE FROM usuarios WHERE colaborador_id >= 50;")
    c.execute("DELETE FROM colaboradores WHERE id >= 50;")
    conn.commit()
    conn.close()


def test_exportar_espelho_consolidado_xlsx_e_csv():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    admin = c.fetchone()
    admin_uid, admin_tv = admin[0], admin[1]
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(admin_uid),
        "user_id": admin_uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": admin_tv,
    })
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Export XLSX
    res_xlsx = client.get(
        "/api/relatorios/exportar?tipo=espelho_consolidado&formato=xlsx&competencia=2026-05",
        headers=headers,
    )
    assert res_xlsx.status_code == 200
    assert "spreadsheetml" in res_xlsx.headers.get("content-type", "")

    # Parse openpyxl workbook
    wb = openpyxl.load_workbook(io.BytesIO(res_xlsx.content))
    ws = wb.active
    assert ws is not None
    assert "Espelho" in ws.title or "Relatório" in ws.title
    headers_row = [cell.value for cell in ws[2]]  # Linha de cabeçalho
    assert any("Colaborador" in str(h) for h in headers_row)
    assert any("Matrícula" in str(h) for h in headers_row)

    # 2. Export CSV
    res_csv = client.get(
        "/api/relatorios/exportar?tipo=espelho_consolidado&formato=csv&competencia=2026-05",
        headers=headers,
    )
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers.get("content-type", "")
    content_text = res_csv.content.decode("utf-8-sig")
    assert ";" in content_text
    lines = content_text.strip().split("\n")
    assert len(lines) >= 2


def test_exportar_banco_horas_consolidado():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    admin = c.fetchone()
    admin_uid, admin_tv = admin[0], admin[1]
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(admin_uid),
        "user_id": admin_uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": admin_tv,
    })
    headers = {"Authorization": f"Bearer {token}"}

    res_xlsx = client.get(
        "/api/relatorios/exportar?tipo=banco_horas_consolidado&formato=xlsx",
        headers=headers,
    )
    assert res_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res_xlsx.content))
    ws = wb.active
    headers_row = [cell.value for cell in ws[2]]
    assert any("Saldo" in str(h) for h in headers_row)


def test_exportar_desvios_e_absenteismo():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    admin = c.fetchone()
    admin_uid, admin_tv = admin[0], admin[1]
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(admin_uid),
        "user_id": admin_uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": admin_tv,
    })
    headers = {"Authorization": f"Bearer {token}"}

    # Desvios
    res_desvios = client.get(
        "/api/relatorios/exportar?tipo=desvios_inconsistencias&formato=csv",
        headers=headers,
    )
    assert res_desvios.status_code == 200
    csv_text = res_desvios.content.decode("utf-8-sig")
    assert ";" in csv_text

    # Absenteísmo
    res_abs = client.get(
        "/api/relatorios/exportar?tipo=absenteismo_atestados&formato=xlsx",
        headers=headers,
    )
    assert res_abs.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(res_abs.content))
    ws = wb.active
    headers_row = [cell.value for cell in ws[2]]
    assert any("Absenteísmo" in str(h) or "Faltas" in str(h) for h in headers_row)


def test_relatorio_respeita_escopo_rbac_solicitante():
    conn = get_connection()
    c = conn.cursor()
    now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Cria Supervisor (ID 60), Liderado (ID 61), e Outro (ID 62)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (60, 1, NULL, 'Supervisor Relatorio', '11133344455', 'MAT-SUP-60', 'Supervisor', 'Operações')
    """)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (61, 1, 60, 'Liderado Relatorio', '22244455566', 'MAT-LID-61', 'Operador', 'Operações')
    """)
    c.execute("""
        INSERT INTO colaboradores (id, empresa_id, gestor_id, nome, cpf, matricula, cargo, departamento)
        VALUES (62, 1, NULL, 'Outro Setor', '33355566677', 'MAT-OUT-62', 'Dev', 'Tecnologia')
    """)
    c.execute("""
        INSERT INTO usuarios (colaborador_id, email, senha_hash, role, token_version, ativo, criado_em)
        VALUES (60, 'supervisor.rel@empresa.com', 'hash', 'gestor', 1, 1, ?)
    """, (now_iso,))
    sup_uid = c.lastrowid
    conn.commit()
    conn.close()

    client = TestClient(app)
    token_sup = SecurityEngine.create_access_token({
        "sub": str(sup_uid),
        "user_id": sup_uid,
        "role": "gestor",
        "colaborador_id": 60,
        "empresa_id": 1,
        "tv": 1,
    })
    headers_sup = {"Authorization": f"Bearer {token_sup}"}

    res = client.get(
        "/api/relatorios/exportar?tipo=espelho_consolidado&formato=csv",
        headers=headers_sup,
    )
    assert res.status_code == 200
    csv_text = res.content.decode("utf-8-sig")

    # Liderado 61 deve estar no relatório do Supervisor 60
    assert "Liderado Relatorio" in csv_text
    # Colaborador 62 de outro setor NÃO deve estar no relatório
    assert "Outro Setor" not in csv_text


def test_tipo_relatorio_invalido_retorna_400():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, token_version FROM usuarios WHERE role = 'admin' LIMIT 1;")
    admin = c.fetchone()
    admin_uid, admin_tv = admin[0], admin[1]
    conn.close()

    client = TestClient(app)
    token = SecurityEngine.create_access_token({
        "sub": str(admin_uid),
        "user_id": admin_uid,
        "role": "admin",
        "colaborador_id": 1,
        "empresa_id": 1,
        "tv": admin_tv,
    })
    headers = {"Authorization": f"Bearer {token}"}

    res = client.get("/api/relatorios/exportar?tipo=relatorio_inexistente", headers=headers)
    assert res.status_code in (400, 422)
