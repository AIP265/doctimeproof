<<<<<<< HEAD
import shutil
from pathlib import Path

from pytest import fixture, raises
from test_generating_and_loading_ca_certificate import create_test_ca

from crypto.generate_certificate import (
    _check_existing_certficate,
    generate_signing_cert,
)


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
=======
from pytest import raises
from pathlib import Path
import shutil

from crypto.generate_certificate import generate_signing_cert, check_existing_certficate
from test_generating_and_loading_ca_certificate import create_test_ca


def prepare_directory():
    path = Path("data/certs")
    if path.exists():
        shutil.rmtree(path)
>>>>>>> d609387 (Updated certificates generating and added tests:)


def prepare_test_certs_dir():
    create_test_ca("Test CA Organisation")
    path = Path("data/certs/sign_certs")
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()


def test_generating_signing_cert():
    prepare_test_certs_dir()
<<<<<<< HEAD
    generate_signing_cert("Test Organisation", "Test Common Name")
    assert _check_existing_certficate(
=======
    generate_signing_cert("Test Organisation", "Test Common Name", 0)
    assert check_existing_certficate(
>>>>>>> d609387 (Updated certificates generating and added tests:)
        Path("data/certs/sign_certs/cert0"),
        "signer",
        "Test Organisation",
        "Test Common Name",
    )
<<<<<<< HEAD
=======
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)


def test_generating_signing_cert_typerror_exceptions():
    prepare_test_certs_dir()
    with raises(TypeError):
<<<<<<< HEAD
        generate_signing_cert(464532, "Test Common Name")
    with raises(TypeError):
        generate_signing_cert("Test Organisation", 213214)


def test_generates_next_certificate():
    prepare_test_certs_dir()

    generate_signing_cert("Test Organisation", "First")
    generate_signing_cert("Test Organisation", "Second")

    assert Path("data/certs/sign_certs/cert0/signer.crt").is_file()
    assert Path("data/certs/sign_certs/cert1/signer.crt").is_file()
=======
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
>>>>>>> d609387 (Updated certificates generating and added tests:)
