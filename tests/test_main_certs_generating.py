<<<<<<< HEAD
from hashlib import sha256
from pathlib import Path

from pytest import fixture, raises

from crypto.generate_certificate import (
    CA_COMMON_NAME,
    _check_existing_certficate,
    generate_certificates,
)


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_simple_generating():
    generate_certificates("Test Organization", "Test Common Name")
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")
    assert _check_existing_certficate(
        ca_path, "ca", "Test Organization", CA_COMMON_NAME
    )
    assert _check_existing_certficate(
        sign_path, "signer", "Test Organization", "Test Common Name"
    )


def test_double_generating():
=======
from pytest import raises
from pathlib import Path
import shutil
from hashlib import sha256

from crypto.generate_certificate import (
    generate_certificates,
    check_existing_certficate,
    CA_COMMON_NAME,
)


def prepare_directory():
    path = Path("data/certs")
    if path.exists():
        shutil.rmtree(path)


def test_simple_generating():
    prepare_directory()
    generate_certificates("Test Organization", "Test Common Name")
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")
    assert check_existing_certficate(ca_path, "ca", "Test Organization", CA_COMMON_NAME)
    assert check_existing_certficate(
        sign_path, "signer", "Test Organization", "Test Common Name"
    )
    prepare_directory()


def test_double_generating():
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)
    generate_certificates("Test Organization", "Test Common Name")
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs")

    with open(ca_path / "ca.crt", "rb") as f:
        first_ca_hash = sha256(f.read()).hexdigest()

    generate_certificates("Test Organization", "Test Common Name 2")

    with open(ca_path / "ca.crt", "rb") as f:
        second_ca_hash = sha256(f.read()).hexdigest()

    assert first_ca_hash == second_ca_hash
    assert (sign_path / "cert0").exists()
    assert (sign_path / "cert1").exists()

<<<<<<< HEAD
    assert _check_existing_certficate(
        sign_path / "cert0", "signer", "Test Organization", "Test Common Name"
    )
    assert _check_existing_certficate(
        sign_path / "cert1",
        "signer",
        "Test Organization",
        "Test Common Name 2",
    )


def test_typeerror_exception():
=======
    assert check_existing_certficate(
        sign_path / "cert0", "signer", "Test Organization", "Test Common Name"
    )
    assert check_existing_certficate(
        sign_path / "cert1", "signer", "Test Organization", "Test Common Name 2"
    )
    prepare_directory()


def test_typeerror_exception():
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)
    with raises(TypeError):
        generate_certificates(123, "Test Common Name")

    with raises(TypeError):
        generate_certificates("Test Organization", 123)
<<<<<<< HEAD


def test_permissionerror_exception():
=======
    prepare_directory()


def test_permissionerror_exception():
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)

    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    path.mkdir(exist_ok=True)

    path.chmod(0o000)

    with raises(PermissionError):
        generate_certificates("Test Organization", "Test Common Name")

    path.chmod(0o777)
<<<<<<< HEAD
=======
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)
