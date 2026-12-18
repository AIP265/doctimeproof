# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
src = project_root / "src"
sys.path[:0] = [str(src), str(src / "doctimeproof")]

import config as app_config  # noqa: E402

app_config.config = app_config.Config(
    general=app_config.GeneralConfig(organization_name="Doctimeproof"),
    fonts=app_config.FontsConfig(base_dir=project_root / "fonts"),
    server=app_config.ServerConfig(),
    certificate=app_config.CertificateConfig(
        ca_common_name="Doctimeproof Root CA",
        signing_common_name="Doctimeproof",
    ),
)

project = "Doctimeproof"
copyright = (
    "2026, Пашин Ярослав, "
    + "Ростовцев Арсений, "
    + "Семендилов Пётр, "
    + "Топычканов Алексей"
)
author = (
    "Пашин Ярослав, "
    + "Ростовцев Арсений, "
    + "Семендилов Пётр, "
    + "Топычканов Алексей"
)

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = ["sphinx.ext.autodoc", "sphinx.ext.viewcode", "sphinx_rtd_theme"]

autodoc_default_options = {
    "members": True,
    "private-members": True,
    "special-members": "__init__",
}

templates_path = ["_templates"]
exclude_patterns = ["_build", "html", "Thumbs.db", ".DS_Store"]

language = "ru"

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = "sphinx_rtd_theme"
html_static_path = []
