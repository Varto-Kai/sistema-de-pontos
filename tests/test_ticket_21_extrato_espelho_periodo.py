import io
import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import app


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


@pytest.fixture
def colab2_headers(client):
    res = client.post("/api/auth/login", json={"email": "carlos@tangerino.com.br", "senha": "carlos123"})
    assert res.status_code == 200, f"Falha no login colab 2: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_extrato_espelho_download_pdf_colaborador(client, colab_headers):
    """
    TASK-104: Colaborador autenticado baixa seu próprio extrato do espelho em PDF oficial.
    Valida status 200, Content-Type application/pdf, header Content-Disposition e formato %PDF.
    """
    res = client.get("/api/espelho/extrato?formato=pdf&mes_ano=2026-11", headers=colab_headers)
    assert res.status_code == 200, f"Falha no download PDF: {res.text}"
    assert res.headers["content-type"] == "application/pdf"
    assert "attachment; filename=" in res.headers["content-disposition"]
    assert "extrato_espelho_MAT-1001_2026-11.pdf" in res.headers["content-disposition"]

    # Valida cabeçalho mágico de documento PDF válido
    assert res.content.startswith(b"%PDF"), "O arquivo baixado deve ser um PDF binário válido"
    assert len(res.content) > 1000, "O PDF gerado deve conter bytes substanciais da folha"


def test_extrato_espelho_download_xlsx_colaborador(client, colab_headers):
    """
    TASK-104: Colaborador autenticado baixa seu espelho em formato planilha Excel (XLSX).
    Valida status 200, media_type XLSX, Content-Disposition e formato ZIP/OpenXML.
    """
    res = client.get("/api/espelho/extrato?formato=xlsx&mes_ano=2026-11", headers=colab_headers)
    assert res.status_code == 200, f"Falha no download XLSX: {res.text}"
    assert "openxmlformats" in res.headers["content-type"]
    assert "extrato_espelho_MAT-1001_2026-11.xlsx" in res.headers["content-disposition"]

    # Formato XLSX é um arquivo compactado ZIP (PK\x03\x04)
    assert res.content.startswith(b"PK"), "O arquivo baixado deve ser um arquivo OpenXML/XLSX válido"
    assert len(res.content) > 1000


def test_extrato_espelho_download_csv_colaborador(client, colab_headers):
    """
    TASK-104: Colaborador baixa o extrato completo em CSV interoperável.
    Valida status 200, media_type text/csv e presença de dados de colaborador e jornada.
    """
    res = client.get("/api/espelho/extrato?formato=csv&mes_ano=2026-11", headers=colab_headers)
    assert res.status_code == 200, f"Falha no download CSV: {res.text}"
    assert "text/csv" in res.headers["content-type"]
    assert "extrato_espelho_MAT-1001_2026-11.csv" in res.headers["content-disposition"]

    texto_csv = res.text
    assert "EXTRATO DO ESPELHO DE PONTO ELETRONICO" in texto_csv
    assert "Victor Lacerda" in texto_csv
    assert "MAT-1001" in texto_csv
    assert "Horas_Trabalhadas" in texto_csv
    assert "TOTAIS DO PERIODO" in texto_csv
    assert "AUTENTICACAO DIGITAL SHA-256" in texto_csv


def test_extrato_espelho_filtro_periodo_customizado(client, colab_headers):
    """
    TASK-104: Filtro de período customizado (ex: ciclo de folha 16/10/2026 a 15/11/2026).
    Valida apuração de período e download do extrato com range de datas.
    """
    # 1. Apuração via endpoint flexível de tratamento
    res_trat = client.get(
        "/api/tratamento/1?data_inicio=2026-10-16&data_fim=2026-11-15",
        headers=colab_headers
    )
    assert res_trat.status_code == 200, f"Erro na apuração do período: {res_trat.text}"
    dados = res_trat.json()
    assert dados["periodo"]["data_inicio"] == "2026-10-16"
    assert dados["periodo"]["data_fim"] == "2026-11-15"
    assert len(dados["dias"]) == 31, "Deve apurar exatamente 31 dias entre 16/10 e 15/11"

    # 2. Download do extrato completo no período customizado
    res_down = client.get(
        "/api/espelho/extrato?data_inicio=2026-10-16&data_fim=2026-11-15&formato=pdf",
        headers=colab_headers
    )
    assert res_down.status_code == 200
    assert "extrato_espelho_MAT-1001_2026-10-16_a_2026-11-15.pdf" in res_down.headers["content-disposition"]
    assert res_down.content.startswith(b"%PDF")


def test_extrato_espelho_datas_invalidas_retorna_erro_cliente(client, colab_headers):
    """
    TASK-104: Validações de data no filtro de período.
    Data inicial maior que data final ou formato inválido devem rejeitar com 400 ou 422.
    """
    # Data início posterior à data fim
    res_inv = client.get(
        "/api/tratamento/1?data_inicio=2026-11-20&data_fim=2026-11-10",
        headers=colab_headers
    )
    assert res_inv.status_code in (400, 422)
    assert "data inicial não pode ser superior à data final" in res_inv.text.lower()

    # Formato inválido
    res_fmt = client.get(
        "/api/tratamento/1?data_inicio=10/11/2026&data_fim=20/11/2026",
        headers=colab_headers
    )
    assert res_fmt.status_code in (400, 422)
    assert "formato de data inválido" in res_fmt.text.lower()


def test_extrato_espelho_seguranca_rbac_colaborador_nao_baixa_alheio(client, colab_headers, gestor_headers):
    """
    TASK-104: Proteção RBAC e privacidade LGPD.
    Colaborador não pode baixar extrato de outro colaborador (HTTP 403).
    Gestor pode baixar de colaborador da sua equipe (HTTP 200).
    """
    # Colaborador (ID 1 - Victor) tenta baixar de Carlos (ID 3) -> 403 Forbidden
    res_proibido = client.get(
        "/api/espelho/extrato?colaborador_id=3&formato=pdf",
        headers=colab_headers
    )
    assert res_proibido.status_code == 403, "Colaborador não deve acessar espelho de outro trabalhador"

    # Gestor baixa de liderado da sua equipe (ID 1) -> 200 OK
    res_gestor = client.get(
        "/api/espelho/extrato?colaborador_id=1&formato=pdf",
        headers=gestor_headers
    )
    assert res_gestor.status_code == 200, f"Gestor deve ter acesso ao espelho da equipe: {res_gestor.text}"
    assert res_gestor.content.startswith(b"%PDF")


def test_frontend_componentes_extrato_e_filtro_periodo():
    """
    TASK-104: Valida a presença dos seletores e controles de ação na página do espelho.
    """
    timesheet_path = Path("frontend/src/features/espelho/pages/TimesheetPage.tsx")
    assert timesheet_path.exists(), "TimesheetPage.tsx não encontrado"
    content = timesheet_path.read_text(encoding="utf-8")

    # Controles de download
    assert 'id="btn-baixar-extrato"' in content, "Botão 'btn-baixar-extrato' deve existir"
    assert 'id="btn-export-pdf"' in content, "Opção de exportar PDF deve existir"
    assert 'id="btn-export-xlsx"' in content, "Opção de exportar XLSX deve existir"
    assert 'id="btn-export-csv"' in content, "Opção de exportar CSV deve existir"
    assert 'id="btn-imprimir-espelho"' in content, "Opção de imprimir espelho deve existir"

    # Controles de período
    assert 'id="btn-filtro-mes"' in content, "Toggle de filtro por mês deve existir"
    assert 'id="btn-filtro-periodo"' in content, "Toggle de período personalizado deve existir"
    assert 'id="input-data-inicio"' in content, "Input data de início deve existir"
    assert 'id="input-data-fim"' in content, "Input data de fim deve existir"
