from pytest import raises
from pathlib import Path
import shutil

from crypto.generate_certificate import generate_signing_cert, check_existing_certficate
from test_generating_and_loading_ca_certificate import create_test_ca


def prepare_directory():
    path = Path("data/certs")
    if path.exists():
        shutil.rmtree(path)


def prepare_test_certs_dir():
    create_test_ca("Test CA Organisation")
    path = Path("data/certs/sign_certs")
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()


def test_generating_signing_cert():
    prepare_test_certs_dir()
    generate_signing_cert("Test Organisation", "Test Common Name", 0)
    assert check_existing_certficate(
        Path("data/certs/sign_certs/cert0"),
        "signer",
        "Test Organisation",
        "Test Common Name",
    )
    prepare_directory()


def test_generating_signing_cert_typerror_exceptions():
    prepare_test_certs_dir()
    with raises(TypeError):
        generate_signing_cert(464532, "Test Common Name", 0)
    with raises(TypeError):
        generate_signing_cert("Test Organisation", 213214, 0)
    with raises(TypeError):
        generate_signing_cert("Test Organisation", "Test Common Name", "123")
    prepare_directory()


def test_generating_signing_cert_oserror_exceptions():
    prepare_test_certs_dir()
    generate_signing_cert("Test Organisation", "Test Common Name", 0)
    with raises(OSError):
        generate_signing_cert("Test Organisation", "Test Common Name", 0)
    prepare_directory()
