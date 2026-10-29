import shutil
from pathlib import Path

from pytest import fixture, raises

from crypto.generate_certificate import (
    _check_existing_certficate,
    generate_signing_cert,
)
from tests.crypto.test_generating_and_loading_ca_certificate import (
    create_test_ca,
)


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def prepare_test_certs_dir():
    create_test_ca("Test CA Organisation")
    path = Path("data/certs/sign_certs")
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()


def test_generating_signing_cert():
    prepare_test_certs_dir()
    generate_signing_cert("Test Organisation", "Test Common Name")
    assert _check_existing_certficate(
        Path("data/certs/sign_certs/cert0"),
        "signer",
        "Test Organisation",
        "Test Common Name",
    )


def test_generating_signing_cert_typerror_exceptions():
    prepare_test_certs_dir()
    with raises(TypeError):
        generate_signing_cert(464532, "Test Common Name")
    with raises(TypeError):
        generate_signing_cert("Test Organisation", 213214)


def test_generates_next_certificate():
    prepare_test_certs_dir()

    generate_signing_cert("Test Organisation", "First")
    generate_signing_cert("Test Organisation", "Second")

    assert Path("data/certs/sign_certs/cert0/signer.crt").is_file()
    assert Path("data/certs/sign_certs/cert1/signer.crt").is_file()
