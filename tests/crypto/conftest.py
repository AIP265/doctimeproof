from pytest import fixture

import crypto.crypto_config as config


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(config, "CONFIG_PATH", tmp_path / "crypto_config.json")
    config.save_config(
        "Test Organization",
        "Test CA",
        "Test Signer",
    )
