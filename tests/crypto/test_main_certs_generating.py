from hashlib import sha256
from pathlib import Path

from pytest import raises

from crypto.generate_certificate import (
    _check_existing_certficate,
    generate_certificates,
)


def test_simple_generating():
    generate_certificates(
        "Test Organization", "Test CA Common Name", "Test Common Name"
    )
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")
    assert _check_existing_certficate(ca_path, "ca")
    assert _check_existing_certficate(sign_path, "signer")


def test_double_generating():
    generate_certificates(
        "Test Organization", "Test CA Common Name", "Test Common Name"
    )
    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs")

    with open(ca_path / "ca.crt", "rb") as f:
        first_ca_hash = sha256(f.read()).hexdigest()

    generate_certificates(
        "Test Organization", "Test CA Common Name", "Test Common Name 2"
    )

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


def test_typeerror_exception():
    with raises(TypeError):
        generate_certificates(123, "Test CA Common Name", "Test Common Name")

    with raises(TypeError):
        generate_certificates("Test Organization", 123, "Test Common Name")

    with raises(TypeError):
        generate_certificates("Test Organization", "Test CA Common Name", 123)


def test_permissionerror_exception():

    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    path.mkdir(exist_ok=True)

    path.chmod(0o000)

    with raises(PermissionError):
        generate_certificates(
            "Test Organization", "Test CA Common Name", "Test Common Name"
        )

    path.chmod(0o777)
