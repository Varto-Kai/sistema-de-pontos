"""TASK-134 (P2): navegação categorizada do Kairós.

A configuração canônica de navegação saiu da antiga `AppSidebar.tsx` e passou a
viver em `layouts/navigation.ts`, consumida pela Top Dynamic Action Bar
(mega menu no desktop, sheet no mobile) conforme AGENTS.md §2.
"""
from pathlib import Path


NAV_PATH = Path("frontend/src/layouts/navigation.ts")


def test_navegacao_configuracao_hierarquia_e_grupos():
    """Valida a estrutura de dados NAVIGATION_CONFIG com 4 grupos categorizados."""
    assert NAV_PATH.exists(), "navigation.ts não encontrado"
    content = NAV_PATH.read_text(encoding="utf-8")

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

    # 4. Compliance (categoria expansível, auditoria e controle)
    assert "id: 'compliance'" in content
    assert "title: 'Compliance'" in content
    assert "title: 'Painel Gestor (PTRP)'" in content
    assert "title: 'Auditoria & Fiscal'" in content
    assert "title: 'Convites & Acessos'" in content
    assert "title: 'Frota de Totens'" in content


def test_navegacao_rbac_e_acesso_restrito():
    """Valida que o controle de acesso (RBAC) está estritamente respeitado nas categorias."""
    assert NAV_PATH.exists(), "navigation.ts não encontrado"
    content = NAV_PATH.read_text(encoding="utf-8")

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


def test_shell_superior_mega_menu_e_navegacao_mobile():
    """Valida o shell P2: TopBar, mega menu acessível e sheet mobile substituem a sidebar."""
    layout_path = Path("frontend/src/layouts/AppLayout.tsx")
    topbar_path = Path("frontend/src/layouts/TopBar.tsx")
    mega_path = Path("frontend/src/layouts/MegaMenu.tsx")
    mobile_path = Path("frontend/src/layouts/MobileNavSheet.tsx")

    for path in (layout_path, topbar_path, mega_path, mobile_path):
        assert path.exists(), f"{path.name} não encontrado"

    layout = layout_path.read_text(encoding="utf-8")
    assert "TopBar" in layout
    assert "conteudo-principal" in layout, "Skip link deve apontar para o conteúdo principal"
    assert "AppSidebar" not in layout, "O shell não deve mais usar a sidebar lateral"

    mega = mega_path.read_text(encoding="utf-8")
    assert "aria-expanded" in mega, "Gatilhos do mega menu precisam expor aria-expanded"
    assert "'Escape'" in mega, "Mega menu deve fechar com Esc"
    assert "aria-current" in mega, "Link ativo deve ser anunciado com aria-current"

    topbar = topbar_path.read_text(encoding="utf-8")
    assert "CommandPalette" in topbar
    assert "MobileNavSheet" in topbar
    assert "controlKey" in topbar or "ctrlKey" in topbar, "Atalho ⌘K/Ctrl+K deve existir"
