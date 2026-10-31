from pytest import fixture

import crypto.generate_certificate as gen_certs


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(gen_certs, "ORGANIZATION_NAME", "Test Organization")
    monkeypatch.setattr(gen_certs, "CA_COMMON_NAME", "Test CA")
    monkeypatch.setattr(gen_certs, "SIGNING_COMMON_NAME", "Test Signer")
