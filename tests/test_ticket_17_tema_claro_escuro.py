import pytest
from pathlib import Path

def test_task_065_tailwind_custom_variant_dark():
    """Garante que frontend/src/index.css define a variante dark via classe para Tailwind v4."""
    css_path = Path("frontend/src/index.css")
    assert css_path.exists(), "frontend/src/index.css não encontrado"
    content = css_path.read_text(encoding="utf-8")
    assert "@custom-variant dark" in content, (
        "Diretiva '@custom-variant dark' não encontrada em index.css"
    )
    assert "(&:where(.dark, .dark *))" in content, (
        "Seletor de classe '(&:where(.dark, .dark *))' não configurado em index.css"
    )


def test_task_065_theme_store_color_scheme_and_listener():
    """Garante que theme-store.ts sincroniza colorScheme e escuta prefers-color-scheme."""
    store_path = Path("frontend/src/core/theme/theme-store.ts")
    assert store_path.exists(), "theme-store.ts não encontrado"
    content = store_path.read_text(encoding="utf-8")

    assert "root.style.colorScheme = resolved" in content, (
        "Sincronização de style.colorScheme ausente no theme-store.ts"
    )
    assert "prefers-color-scheme: dark" in content, (
        "Verificação de preferência de sistema ausente no theme-store.ts"
    )
    assert "addEventListener" in content or "addListener" in content, (
        "Listener de alteração do tema do sistema ausente no theme-store.ts"
    )


def test_task_065_index_html_anti_fouc():
    """Garante script inline preventivo anti-FOUC em index.html."""
    html_path = Path("frontend/index.html")
    assert html_path.exists(), "frontend/index.html não encontrado"
    content = html_path.read_text(encoding="utf-8")

    assert "kairos-theme" in content, "Script anti-FOUC não consulta kairos-theme no localStorage"
    assert "document.documentElement.classList.add('dark')" in content, (
        "Script anti-FOUC não aplica classe .dark no html"
    )
    assert "document.documentElement.style.colorScheme" in content, (
        "Script anti-FOUC não define colorScheme no html"
    )


def test_task_065_theme_toggle_accessibility():
    """Garante atributos de acessibilidade no ThemeToggle."""
    toggle_path = Path("frontend/src/components/ui/ThemeToggle.tsx")
    assert toggle_path.exists(), "ThemeToggle.tsx não encontrado"
    content = toggle_path.read_text(encoding="utf-8")

    assert 'type="button"' in content, "type='button' ausente no ThemeToggle"
    assert "aria-label=" in content, "aria-label ausente no ThemeToggle"
    assert "title=" in content, "title ausente no ThemeToggle"


def test_task_065_built_css_contains_dark_selector():
    """Garante que o CSS construído pelo Tailwind v4 utiliza seletores :where(.dark)."""
    dist_dir = Path("frontend/dist/assets")
    if not dist_dir.exists():
        pytest.skip("frontend/dist/assets não existe; execute npm run build primeiro")
    
    css_files = list(dist_dir.glob("*.css"))
    assert len(css_files) > 0, "Nenhum arquivo CSS encontrado em frontend/dist/assets"
    
    found_dark_selector = False
    for css_file in css_files:
        content = css_file.read_text(encoding="utf-8")
        if ":where(.dark" in content:
            found_dark_selector = True
            break
            
    assert found_dark_selector, "Nenhum seletor ':where(.dark' encontrado nos arquivos CSS gerados"
