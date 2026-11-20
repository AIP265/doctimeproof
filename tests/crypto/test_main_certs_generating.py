from hashlib import sha256
from pathlib import Path

from pytest import raises

import config as app_config
from crypto.checking_certificate import _check_existing_certficate
from crypto.generate_certificate import generate_certificates


def test_simple_generating():
    generate_certificates()
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")
    assert _check_existing_certficate(ca_path, "ca")
    assert _check_existing_certficate(sign_path, "signer")


def test_double_generating(monkeypatch):
    generate_certificates()
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs")

    with open(ca_path / "ca.crt", "rb") as f:
        first_ca_hash = sha256(f.read()).hexdigest()
    monkeypatch.setattr(
        app_config.config,
        "certificate",
        app_config.CertificateConfig(
            ca_common_name="Test CA", signing_common_name="New Signer"
        ),
    )
    generate_certificates()

    with open(ca_path / "ca.crt", "rb") as f:
        second_ca_hash = sha256(f.read()).hexdigest()

    assert first_ca_hash == second_ca_hash
    assert (sign_path / "cert0").exists()
    assert (sign_path / "cert1").exists()

    assert _check_existing_certficate(sign_path / "cert0", "signer") is False
    assert _check_existing_certficate(
        sign_path / "cert1",
        "signer",
    )


def test_permissionerror_exception():

    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    path.mkdir(exist_ok=True)

    path.chmod(0o000)

    with raises(PermissionError):
        generate_certificates()

    path.chmod(0o777)
