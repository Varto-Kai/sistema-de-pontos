import pytest
from pathlib import Path


def test_sidebar_configuracao_hierarquia_e_accordions():
    """Valida a estrutura de dados NAVIGATION_CONFIG da nova Sidebar com 4 grupos categorizados."""
    sidebar_path = Path("frontend/src/layouts/AppSidebar.tsx")
    assert sidebar_path.exists(), "AppSidebar.tsx não encontrado"
    content = sidebar_path.read_text(encoding="utf-8")

    # 1. Visão Geral (itens fixos no topo, não colapsável)
    assert "id: 'visao_geral'" in content
    assert "title: 'Visão Geral'" in content
    assert "collapsible: false" in content
    assert "title: 'Dashboard'" in content
    assert "title: 'Central de Pendências'" in content

    # 2. Meu Espaço (categoria expansível, autoatendimento)
    assert "id: 'meu_espaco'" in content
    assert "title: 'Meu Espaço'" in content
    assert "title: 'Bater Ponto'" in content
    assert "url: '/espelho'" in content
    assert "title: 'Assinatura de Folha'" in content
    assert "title: 'Meus Documentos'" in content

    # 3. Gestão & Pessoas (categoria expansível, líderes e RH)
    assert "id: 'gestao_pessoas'" in content
    assert "title: 'Gestão & Pessoas'" in content
    assert "title: 'Colaboradores'" in content
    assert "title: 'Escalas & Plantões'" in content
    assert "title: 'Gestão de Férias'" in content
    assert "title: 'Admissão Digital'" in content
    assert "title: 'Prontuário GED'" in content

    # 4. Administração & Controle (categoria expansível, TI e Diretoria)
    assert "id: 'administracao_controle'" in content
    assert "title: 'Administração & Controle'" in content
    assert "title: 'Painel Gestor (PTRP)'" in content
    assert "title: 'Auditoria & Fiscal'" in content
    assert "title: 'Convites & Acessos'" in content


def test_sidebar_rbac_e_acesso_restrito():
    """Valida que o controle de acesso (RBAC) está estritamente respeitado nas novas categorias."""
    sidebar_path = Path("frontend/src/layouts/AppSidebar.tsx")
    content = sidebar_path.read_text(encoding="utf-8")

    # Assinatura de Folha NÃO deve listar 'colaborador'
    assinaturas_idx = content.find("title: 'Assinatura de Folha'")
    bloco_assinaturas = content[assinaturas_idx : assinaturas_idx + 150]
    assert "'colaborador'" not in bloco_assinaturas, "Assinatura de Folha não deve conter 'colaborador'"
    assert "'gestor'" in bloco_assinaturas
    assert "'admin'" in bloco_assinaturas

    # Escalas & Plantões NÃO deve listar 'colaborador'
    escalas_idx = content.find("title: 'Escalas & Plantões'")
    bloco_escalas = content[escalas_idx : escalas_idx + 150]
    assert "'colaborador'" not in bloco_escalas
    assert "'gestor'" in bloco_escalas
    assert "'admin'" in bloco_escalas

    # Admissão Digital APENAS 'admin'
    admissoes_idx = content.find("title: 'Admissão Digital'")
    bloco_admissoes = content[admissoes_idx : admissoes_idx + 150]
    assert "'colaborador'" not in bloco_admissoes
    assert "'gestor'" not in bloco_admissoes
    assert "'admin'" in bloco_admissoes

    # Auditoria & Fiscal APENAS 'admin'
    admin_idx = content.find("title: 'Auditoria & Fiscal'")
    bloco_admin = content[admin_idx : admin_idx + 150]
    assert "'colaborador'" not in bloco_admin
    assert "'gestor'" not in bloco_admin
    assert "'admin'" in bloco_admin


def test_sidebar_suporte_mini_sidebar_desktop_e_accordions():
    """Valida a presença de suporte a mini-sidebar colapsável (DropdownMenu/Tooltip) e accordions."""
    sidebar_path = Path("frontend/src/layouts/AppSidebar.tsx")
    content = sidebar_path.read_text(encoding="utf-8")

    assert "collapsible=\"icon\"" in content
    assert "isCollapsed" in content
    assert "DropdownMenuContent" in content
    assert "ChevronDown" in content
    assert "toggleGroup" in content
    assert "openGroups" in content
