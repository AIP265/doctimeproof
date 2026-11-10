from pathlib import Path

from pytest import fixture

import config as app_config


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(
        app_config.config,
        "general",
        app_config.GeneralConfig(
            organization_name="Test Organization", data_folder=Path("data")
        ),
    )
    monkeypatch.setattr(
        app_config.config,
        "certificate",
        app_config.CertificateConfig(
            ca_common_name="Test CA", signing_common_name="Test Signer"
        ),
    )
