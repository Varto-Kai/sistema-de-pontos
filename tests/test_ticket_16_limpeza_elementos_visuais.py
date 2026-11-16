import pytest
from pathlib import Path

def test_task_064_header_sem_badge_mtp671():
    """Garante que o badge 'MTP 671' foi removido do cabeçalho da aplicação."""
    layout_path = Path("frontend/src/layouts/AppLayout.tsx")
    assert layout_path.exists(), "AppLayout.tsx não encontrado"
    content = layout_path.read_text(encoding="utf-8")
    assert "MTP 671" not in content, "Badge 'MTP 671' ainda presente no cabeçalho de AppLayout.tsx"


def test_task_064_espelho_sem_citacao_art84_e_sem_botao_assinar():
    """Garante remoção da citação legal do subtítulo e do botão 'Assinar Digitalmente'."""
    timesheet_path = Path("frontend/src/features/espelho/pages/TimesheetPage.tsx")
    assert timesheet_path.exists(), "TimesheetPage.tsx não encontrado"
    content = timesheet_path.read_text(encoding="utf-8")

    assert "Art. 84 Portaria MTP 671/2021" not in content, (
        "Citação 'Art. 84 Portaria MTP 671/2021' ainda presente no subtítulo"
    )
    assert "Assinar Digitalmente" not in content, (
        "Botão 'Assinar Digitalmente' ainda presente na barra de ações do espelho"
    )


def test_task_064_footer_limpo_sem_compliance_clutter_e_stack_info():
    """Garante que o rodapé não exibe badges técnicos/fiscais desnecessários nem a stack de runtime."""
    layout_path = Path("frontend/src/layouts/AppLayout.tsx")
    assert layout_path.exists(), "AppLayout.tsx não encontrado"
    content = layout_path.read_text(encoding="utf-8")

    assert "Conforme Portaria MTP" not in content, "Texto de compliance fiscal ainda presente no footer"
    assert "NSR Criptográfico SHA-256" not in content, "NSR Criptográfico ainda presente no footer"
    assert "Vite + React 19 + FastAPI" not in content, "Divulgação de stack técnica ainda presente no footer"


def test_task_064_login_sem_badges_tecnicos():
    """Garante remoção das tags 'Portaria 671', 'SHA-256 Auth' e '1-Click' da tela de login."""
    login_path = Path("frontend/src/features/auth/pages/LoginPage.tsx")
    assert login_path.exists(), "LoginPage.tsx não encontrado"
    content = login_path.read_text(encoding="utf-8")

    assert "Portaria 671" not in content, "Tag 'Portaria 671' ainda presente no card de login"
    assert "SHA-256 Auth" not in content, "Tag 'SHA-256 Auth' ainda presente no campo de senha"
    assert "1-Click" not in content, "Tag '1-Click' ainda presente no acesso rápido demo"
