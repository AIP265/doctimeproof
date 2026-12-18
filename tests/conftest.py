from pathlib import Path

import config as app_config


def pytest_configure():
    # Backend and docgen load settings while pytest imports the test modules.
    project_root = Path(__file__).resolve().parents[1]
    app_config.config = app_config.Config(
        general=app_config.GeneralConfig(
            organization_name="Test Organization"
        ),
        fonts=app_config.FontsConfig(base_dir=project_root / "fonts"),
        server=app_config.ServerConfig(),
        certificate=app_config.CertificateConfig(
            ca_common_name="Test CA", signing_common_name="Test Signer"
        ),
    )
