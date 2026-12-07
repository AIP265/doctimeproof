import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "src"))


project = "Сервис для защиты авторства документов"
copyright = (
    "2026, Петр Семендилов, Алексей Топычканов, "
    "Ярослав Пашин, Арсений Ростовцев"
)
author = (
    "Петр Семендилов, Алексей Топычканов, Ярослав Пашин, Арсений Ростовцев"
)


extensions = ["sphinx.ext.autodoc", "sphinx.ext.viewcode", "sphinx_rtd_theme"]

autodoc_default_options = {
    "members": True,
    "private-members": True,
    "undoc-members": True,
    "show-inheritance": True,
}

autodoc_mock_imports = ["config"]

templates_path = ["_templates"]
exclude_patterns = []

language = "ru"


html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
