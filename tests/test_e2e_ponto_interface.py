import os
import time
import socket
import threading
import pytest
import uvicorn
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
    reset_ambiente()


def test_e2e_registro_primeiro_ponto_atualiza_interface(server_url):
    """
    Teste E2E de Interface (Playwright):
    Valida que ao bater o 1º ponto (Entrada), a interface visual atualiza imediatamente:
    1. Badge de progresso transiciona de '0/4 batidas' para '1/4 batidas'.
    2. O chip da 1ª etapa ('etapa-chip-1') passa de 'Próxima' para concluído (verde '#46C655')
       com o horário registrado e 'NSR #000000001'.
    3. O chip da 2ª etapa ('etapa-chip-2') transiciona para 'Próxima'.
    """
    reset_ambiente()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        page.goto(server_url)

        # 1. Login como Colaborador
        page.fill("#login-email", "colaborador@tangerino.com.br")
        page.fill("#login-senha", "colab123")
        page.click("#login-btn-submit")

        # Aguarda sair da tela de login e carregar workspace na aba de registro
        page.wait_for_selector("#aba-registro", state="visible", timeout=8000)

        # 2. Verificar Estado Inicial da Interface
        badge = page.locator("#ponto-progresso-badge")
        assert "0/4 batidas" in badge.inner_text(), f"Badge inicial incorreto: {badge.inner_text()}"

        status_1 = page.locator("#etapa-status-1")
        assert "Próxima" in status_1.inner_text(), f"Etapa 1 deveria ser Próxima, mas estava: {status_1.inner_text()}"

        status_2 = page.locator("#etapa-status-2")
        assert "Pendente" in status_2.inner_text(), f"Etapa 2 deveria ser Pendente, mas estava: {status_2.inner_text()}"

        # 3. Executar o 1º Ponto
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

        # 4. Aguardar Confirmação de Sucesso
        feedback = page.locator("#registro-feedback")
        feedback.wait_for(state="visible", timeout=8000)
        assert "Marcação registrada" in feedback.inner_text()

        # 5. Validação Crítica da Interface Pós-Batida
        # O badge deve mudar para 1/4 batidas
        page.wait_for_function(
            "document.getElementById('ponto-progresso-badge') && document.getElementById('ponto-progresso-badge').innerText.includes('1/4')",
            timeout=5000
        )
        assert "1/4 batidas" in badge.inner_text()

        # O chip da Etapa 1 DEVE ser atualizado com NSR e status concluído
        page.wait_for_function(
            "document.getElementById('etapa-status-1') && document.getElementById('etapa-status-1').innerText.includes('NSR')",
            timeout=5000
        )
        assert "NSR #" in status_1.inner_text(), f"Etapa 1 não atualizou NSR: {status_1.inner_text()}"

        # O chip da Etapa 2 DEVE transicionar para 'Próxima'
        assert "Próxima" in status_2.inner_text(), f"Etapa 2 não transicionou para Próxima: {status_2.inner_text()}"

        browser.close()

    reset_ambiente()
