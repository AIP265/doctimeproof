from pytest import raises, fixture
from pathlib import Path
from hashlib import sha256

from crypto.generate_certificate import (
    generate_certificates,
    check_existing_certficate,
    CA_COMMON_NAME,
)


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_simple_generating():
    generate_certificates("Test Organization", "Test Common Name")
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")
    assert check_existing_certficate(
        ca_path, "ca", "Test Organization", CA_COMMON_NAME
    )
    assert check_existing_certficate(
        sign_path, "signer", "Test Organization", "Test Common Name"
    )


def test_double_generating():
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

    assert check_existing_certficate(
        sign_path / "cert0", "signer", "Test Organization", "Test Common Name"
    )
    assert check_existing_certficate(
        sign_path / "cert1",
        "signer",
        "Test Organization",
        "Test Common Name 2",
    )


def test_typeerror_exception():
    with raises(TypeError):
        generate_certificates(123, "Test Common Name")

    with raises(TypeError):
        generate_certificates("Test Organization", 123)


def test_permissionerror_exception():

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
