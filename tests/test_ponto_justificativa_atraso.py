import os
import time
import socket
import threading
import pytest
import uvicorn
from fastapi.testclient import TestClient
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

from backend.main import app
from backend.database import get_connection
from reset_ambiente import reset_ambiente


@pytest.fixture(autouse=True)
def clean_db():
    reset_ambiente()
    yield
    reset_ambiente()


def test_tc_atraso_001_status_dia_retorna_exige_justificativa():
    """
    TC-ATRASO-001 (API):
    Verifica se /api/ponto/status-dia/1 retorna exige_justificativa e a mensagem em vermelho
    quando o horário atual diverge em mais de 5 minutos do horário estipulado (08:00).
    """
    client = TestClient(app)
    # Login como Colaborador 1 (Victor Lacerda - horário de entrada previsto 08:00)
    login_res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    res = client.get("/api/ponto/status-dia/1", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert "proxima_etapa" in data
    proxima = data["proxima_etapa"]
    assert proxima["horario_previsto"] == "08:00"

    # Como o teste roda fora da janela 07:55 - 08:05, o desvio é > 5 min e aviso_atraso está presente
    assert proxima["desvio_minutos"] > 5
    assert proxima["aviso_atraso"] == "marcação de ponto em atraso. Por favor justifique para que seu gestor faça avaliação posterior"


def test_tc_atraso_002_aceita_ponto_em_atraso_sem_justificativa_coleta_livre_portaria_671():
    """
    TC-ATRASO-002 (Portaria 671 / TASK-053 - Coleta Livre e Irrestrita):
    Valida que ao marcar ponto fora do horário estipulado sem justificativa,
    o sistema NÃO bloqueia (HTTP 200), assegurando a coleta livre exigida pelos
    Art. 74 e 80 da Portaria MTP nº 671/2021, e registrando o alerta passivo em auditoria.
    """
    client = TestClient(app)
    login_res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    token = login_res.json()["access_token"]

    # Registro de batida às 09:30 (atraso de 90 min em relação às 08:00) sem justificativa
    payload = {
        "colaborador_id": 1,
        "senha": "colab123",
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "data_hora_custom": "2026-11-06T09:30:00-03:00",
        "idempotency_key": "punch_test_sem_just_1"
    }

    res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["sucesso"] is True
    assert "comprovante" in data
    assert "ATRASO_TOLERANCIA" in data["alerta_auditoria"]


def test_tc_atraso_003_aceita_ponto_em_atraso_com_justificativa_e_cria_ajuste_pendente():
    """
    TC-ATRASO-003 (API - Positivo):
    Valida que ao marcar ponto em atraso COM justificativa, a marcação é gravada (HTTP 200)
    e uma pendência é criada na tabela de ajustes com status 'PENDENTE' para avaliação do gestor.
    """
    client = TestClient(app)
    login_res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    token = login_res.json()["access_token"]

    payload = {
        "colaborador_id": 1,
        "senha": "colab123",
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "data_hora_custom": "2026-11-06T09:30:00-03:00",
        "justificativa": "Consulta médica de rotina agendada previamente",
        "idempotency_key": "punch_test_com_just_1"
    }

    res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    data = res.json()
    assert data["sucesso"] is True
    assert "comprovante" in data
    nsr = data["comprovante"]["nsr"]

    # Verificar se a pendência foi registrada na tabela ajustes para o gestor
    from sqlalchemy import text
    with get_connection() as conn:
        ajuste = conn.execute(
            text("SELECT * FROM ajustes WHERE colaborador_id = 1 AND marcacao_id = :nsr AND status = 'PENDENTE'"),
            {"nsr": nsr},
        ).mappings().first()

    assert ajuste is not None
    assert "Consulta médica de rotina agendada previamente" in ajuste["justificativa"]


def test_tc_atraso_004_ponto_dentro_da_tolerancia_aceito_sem_justificativa():
    """
    TC-ATRASO-004 (API - Limiar CLT):
    Batida às 08:03 (desvio = 3 min <= 5 min de tolerância CLT Súmula 366)
    deve ser aceita com sucesso sem exigir justificativa.
    """
    client = TestClient(app)
    login_res = client.post("/api/auth/login", json={"email": "colaborador@kairos.com.br", "senha": "colab123"})
    token = login_res.json()["access_token"]

    payload = {
        "colaborador_id": 1,
        "senha": "colab123",
        "tipo_coletor": "02",
        "indicador_conexao": "1",
        "data_hora_custom": "2026-11-06T08:03:00-03:00",
        "idempotency_key": "punch_test_pontual_1"
    }

    res = client.post("/api/ponto/registrar", json=payload, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["sucesso"] is True


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


@pytest.mark.skipif(sync_playwright is None, reason="playwright não instalado")
def test_tc_atraso_005_e2e_coleta_livre_irrestrita_sem_bloqueio():
    """
    TC-ATRASO-005 (E2E Playwright — Portaria 671 Art. 74/80):
    Valida a COLETA LIVRE E IRRESTRITA no cockpit Kairós:
    1. Loga como colaborador (credenciais reais do backend).
    2. Valida que NÃO há cartão de bloqueio pré-registro por atraso.
    3. Registra ponto mesmo fora do horário estipulado -> HTTP 200 (sem 422).
    4. Valida que o comprovante fiscal (NSR + hash SHA-256 + selo) é exibido.
    5. Valida que a justificativa é voluntária e só aparece APÓS o registro
       (observação pós-batida), nunca como pré-condição.
    """
    reset_ambiente()
    port = find_free_port()
    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                break
        except OSError:
            time.sleep(0.1)
    else:
        pytest.fail(f"Servidor não subiu na porta {port}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()

            page.goto(url)

            # 1. Login como Colaborador (credenciais reais do backend, digitadas manualmente)
            page.fill("#login-email", "colaborador@kairos.com.br")
            page.fill("#login-senha", "colab123")
            page.click("#login-btn-submit")

            page.wait_for_selector("#aba-registro", state="visible", timeout=8000)

            # 2. Sem cartão de bloqueio pré-registro (coleta livre — sem 422, sem modal obrigatório)
            assert page.locator("#card-justificativa-divergencia").count() == 0
            assert page.locator("#modal-justificativa-atraso").count() == 0

            # 3. Registra ponto mesmo fora do horário estipulado (atraso) -> aceito com 200
            page.fill("#registro-senha-usuario", "colab123")
            page.click("#btn-registrar-ponto")

            # Feedback de sucesso (registro concluído, não bloqueado)
            feedback = page.locator("#registro-feedback")
            feedback.wait_for(state="visible", timeout=8000)
            assert "Marcação registrada com sucesso" in feedback.inner_text()

            # 4. Comprovante fiscal exibido (NSR + hash SHA-256 + selo de verificação)
            page.wait_for_selector('text=Selado', timeout=8000)
            assert page.locator('text=Selado').count() == 1
            assert page.locator('text=Hash SHA-256').count() == 1

            # 5. Justificativa voluntária APÓS o registro (observação, não pré-condição)
            # O formulário de observação já está visível com o comprovante.
            page.wait_for_selector('text=Observação (opcional — Portaria 671)', timeout=5000)
            page.fill('textarea', 'Atraso no trânsito — registro livre conforme Portaria 671.')
            page.click('button:has-text("Salvar observação")')

            feedback2 = page.locator("#registro-feedback")
            feedback2.wait_for(state="visible", timeout=5000)
            assert "Observação anotada" in feedback2.inner_text()

            browser.close()
    finally:
        server.should_exit = True
        t.join(timeout=2.0)
        reset_ambiente()
