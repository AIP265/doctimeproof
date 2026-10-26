from pytest import raises
from pathlib import Path
import shutil

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec

from crypto.generate_certificate import (
    load_ca_private_key,
    load_ca_certificate,
    generate_ca_cert,
    check_existing_certficate,
    CA_COMMON_NAME,
)


def prepare_directory():
    path = Path("data/certs")
    if path.exists():
        shutil.rmtree(path)


def create_test_ca(org_name: str):
    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()
    generate_ca_cert(org_name)


def test_private_key_type():
    prepare_directory()

    create_test_ca("Test CA Organisation")
    private_key = load_ca_private_key()
    assert isinstance(private_key, ec.EllipticCurvePrivateKey)
    prepare_directory()


def test_certificate_type():
    create_test_ca("Test CA Organisation")
    certificate = load_ca_certificate()
    assert isinstance(certificate, x509.Certificate)
    prepare_directory()


def test_public_key_equal():
    create_test_ca("Test CA Organisation")
    private_key = load_ca_private_key()
    certificate = load_ca_certificate()
    assert (
        certificate.public_key().public_numbers()
        == private_key.public_key().public_numbers()
    )
    prepare_directory()


def test_certificate_format():
    create_test_ca("Test CA Organisation")
    assert check_existing_certficate(
        Path("data/certs/ca"), "ca", "Test CA Organisation", CA_COMMON_NAME
    )
    prepare_directory()


def test_organisation_name_type_error():
    with raises(TypeError):
        create_test_ca(321731)
    prepare_directory()


def test_os_error():
    with raises(OSError):
        path = Path("data")
        if path.exists():
            shutil.rmtree(path)
        generate_ca_cert("Test CA Organisation")
    prepare_directory()
