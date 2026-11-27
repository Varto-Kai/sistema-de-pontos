import os
import time
import socket
import threading
import pytest
import uvicorn
playwright = pytest.importorskip("playwright")
from playwright.sync_api import sync_playwright
from backend.main import app
from reset_ambiente import reset_ambiente


def find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server_url():
    reset_ambiente()
    port = find_free_port()
    config = uvicorn.Config(app=app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    
    # Aguarda o servidor subir
    url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.1):
                break
        except OSError:
            time.sleep(0.1)
    else:
        pytest.fail(f"Servidor não subiu na porta {port}")
        
    yield url
    server.should_exit = True
    t.join(timeout=2.0)
    reset_ambiente()


def test_e2e_registro_primeiro_ponto_atualiza_interface(server_url):
    """
    Teste E2E de Interface (Playwright) — Single Frontend React 19 (Spec 005 & Spec 008 / ADR-001):
    Valida o fluxo completo de registro na interface SPA oficial:
    1. Acessa a aplicação e realiza login como Colaborador.
    2. Valida carregamento da tela de bater ponto minimalista (Spec 005 - #aba-registro).
    3. Confirma presença do identificador do usuário e relógio.
    4. Preenche a senha de confirmação e clica em Registrar.
    5. Trata modal de justificativa de atraso (caso o horário da máquina exceda tolerância de 08:00).
    6. Valida que o feedback de sucesso (#registro-feedback) é exibido com 'Marcação registrada'.
    7. Valida que o campo de senha foi limpo após o registro.
    8. Valida persistência no banco com geração do NSR sequencial.
    """
    reset_ambiente()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        page.goto(server_url)

        # 1. Login como Colaborador
        page.fill("#login-email", "colaborador@kairos.com.br")
        page.fill("#login-senha", "colab123")
        page.click("#login-btn-submit")

        # Aguarda sair da tela de login e carregar workspace na aba de registro (Spec 005)
        page.wait_for_selector("#aba-registro", state="visible", timeout=8000)

        # 2. Verificar Estado Inicial da Interface Minimalista (Spec 005 - RF-001)
        login_input = page.locator("#ponto-login")
        assert "colaborador@kairos.com.br" in (login_input.input_value() or "")

        # 3. Executar o Registro do Ponto
        page.fill("#registro-senha-usuario", "colab123")
        page.click("#btn-registrar-ponto")

        # Se houver pop-up de atraso (fora de 08:00), preenche a justificativa e confirma
        modal = page.locator("#modal-justificativa-atraso")
        try:
            modal.wait_for(state="visible", timeout=3000)
            page.fill("#modal-input-justificativa-atraso", "Chegada no horário")
            page.click("#btn-confirmar-justificativa-modal")
        except Exception:
            pass

        # 4. Aguardar Confirmação de Sucesso na Interface
        feedback = page.locator("#registro-feedback")
        feedback.wait_for(state="visible", timeout=8000)
        assert "Marcação registrada" in feedback.inner_text()

        # 5. Validação Pós-Batida: Senha deve ser limpa para o próximo ciclo (Spec 005 RF-006)
        senha_val = page.locator("#registro-senha-usuario").input_value()
        assert senha_val == "", f"Campo de senha não foi limpo: '{senha_val}'"

        browser.close()

    # 6. Validação no Banco de Dados
    from sqlalchemy import text
    from backend.database import get_connection
    with get_connection() as conn:
        row = conn.execute(
            text("SELECT nsr, tipo_coletor FROM marcacoes WHERE colaborador_id = 1")
        ).mappings().first()
    assert row is not None, "Marcação não encontrada no banco de dados"
    assert row["nsr"] == 1, f"NSR esperado 1, mas foi {row['nsr']}"

    reset_ambiente()
