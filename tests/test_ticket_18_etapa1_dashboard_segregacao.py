import pytest
from pathlib import Path

def test_etapa1_timesheet_sem_registro():
    """Valida que o histórico de pontos utiliza 'Sem registro' e não 'Sem batida (falta)'."""
    timesheet_path = Path("frontend/src/features/espelho/pages/TimesheetPage.tsx")
    assert timesheet_path.exists(), "TimesheetPage.tsx não encontrado"
    content = timesheet_path.read_text(encoding="utf-8")
    assert "Sem registro" in content, "Texto 'Sem registro' deve estar presente no histórico de pontos"
    assert "Sem batida (falta)" not in content, "Texto 'Sem batida (falta)' não deve mais existir"


def test_etapa1_escalas_acesso_restrito_sidebar_e_rbac():
    """Valida que 'Escalas & Plantões' está restrito a gestor e admin, não visível ao colaborador."""
    sidebar_path = Path("frontend/src/layouts/AppSidebar.tsx")
    assert sidebar_path.exists(), "AppSidebar.tsx não encontrado"
    sidebar_content = sidebar_path.read_text(encoding="utf-8")

    # Garante que na seção de Escalas não consta 'colaborador'
    assert "title: 'Escalas & Plantões'" in sidebar_content
    # Verifica que o bloco do item de menu não tem 'colaborador'
    escalas_idx = sidebar_content.find("title: 'Escalas & Plantões'")
    bloco_escalas = sidebar_content[escalas_idx : escalas_idx + 150]
    assert "'colaborador'" not in bloco_escalas, "Menu 'Escalas & Plantões' não deve listar 'colaborador'"
    assert "'gestor'" in bloco_escalas
    assert "'admin'" in bloco_escalas

    rbac_path = Path("frontend/src/core/auth/rbac.ts")
    assert rbac_path.exists(), "rbac.ts não encontrado"
    rbac_content = rbac_path.read_text(encoding="utf-8")
    assert "'/escalas': ['gestor', 'admin']" in rbac_content, "Rota /escalas deve ser restrita a gestor e admin"


def test_etapa1_dashboard_segregacao_colaborador():
    """Valida que o DashboardPage renderiza ColaboradorDashboardView para papel colaborador."""
    dash_path = Path("frontend/src/features/dashboard/pages/DashboardPage.tsx")
    assert dash_path.exists(), "DashboardPage.tsx não encontrado"
    content = dash_path.read_text(encoding="utf-8")

    assert "ColaboradorDashboardView" in content, "DashboardPage deve importar e usar ColaboradorDashboardView"
    assert "user?.role === 'colaborador'" in content, "DashboardPage deve verificar papel colaborador"

    colab_view_path = Path("frontend/src/features/dashboard/components/ColaboradorDashboardView.tsx")
    assert colab_view_path.exists(), "ColaboradorDashboardView.tsx deve existir"
    colab_content = colab_view_path.read_text(encoding="utf-8")
    assert "Meu Banco de Horas" in colab_content
    assert "Escala da Semana do Meu Time" in colab_content
    assert "Minhas Marcações Recentes (Ledger REP-P)" in colab_content


def test_etapa1_grafico_banco_horas_redimensionado():
    """Valida que o gráfico de evolução mensal de Banco de Horas no dashboard do gestor foi redimensionado."""
    dash_path = Path("frontend/src/features/dashboard/pages/DashboardPage.tsx")
    content = dash_path.read_text(encoding="utf-8")
    assert "h-[210px] w-full" in content, "Gráfico de banco de horas deve ter altura compacta h-[210px]"
    assert "min-h-[320px]" not in content, "min-h-[320px] não deve estar mais presente no gráfico de banco de horas"
