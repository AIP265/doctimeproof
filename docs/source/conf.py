import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

ROOT_DIR = Path(__file__).resolve().parents[2]

docs_config = ModuleType("config")
docs_config.CONFIG_PATH = ROOT_DIR / "config.toml"
docs_config.config = SimpleNamespace(
    general=SimpleNamespace(
        data_folder=Path("data"),
        organization_name="Documentation",
    ),
    fonts=SimpleNamespace(
        base_dir=ROOT_DIR / "fonts",
        regular_font="DejaVuSans.ttf",
        bold_font="DejaVuSans-Bold.ttf",
    ),
)


def get_full_certificate_config():
    return SimpleNamespace(
        organization_name=docs_config.config.general.organization_name,
        ca_common_name="Documentation Root CA",
        signing_common_name="Documentation Signing CA",
    )


docs_config.get_full_certificate_config = get_full_certificate_config
sys.modules["config"] = docs_config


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


templates_path = ["_templates"]
exclude_patterns = []

language = "ru"


html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
