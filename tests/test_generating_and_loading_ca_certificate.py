import shutil
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from pytest import fixture, raises

from crypto.generate_certificate import (
    CA_COMMON_NAME,
    _check_existing_certficate,
    _generate_ca_cert,
    _load_certificate,
    _load_private_key,
)


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def create_test_ca(org_name: str):
    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()
    _generate_ca_cert(org_name)


def test_private_key_type():

    create_test_ca("Test CA Organisation")
    private_key = _load_private_key(Path("data/certs/ca/ca.key"))
    assert isinstance(private_key, ec.EllipticCurvePrivateKey)


def test_certificate_type():
    create_test_ca("Test CA Organisation")
    certificate = _load_certificate(Path("data/certs/ca/ca.crt"))
    assert isinstance(certificate, x509.Certificate)


def test_public_key_equal():
    create_test_ca("Test CA Organisation")
    private_key = _load_private_key(Path("data/certs/ca/ca.key"))
    certificate = _load_certificate(Path("data/certs/ca/ca.crt"))
    assert (
        certificate.public_key().public_numbers()
        == private_key.public_key().public_numbers()
    )


def test_certificate_format():
    create_test_ca("Test CA Organisation")
    assert _check_existing_certficate(
        Path("data/certs/ca"), "ca", "Test CA Organisation", CA_COMMON_NAME
    )


def test_organisation_name_type_error():
    with raises(TypeError):
        create_test_ca(321731)


def test_os_error():
    with raises(OSError):
        path = Path("data")
        if path.exists():
            shutil.rmtree(path)
        _generate_ca_cert("Test CA Organisation")
