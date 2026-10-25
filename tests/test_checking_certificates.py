<<<<<<< HEAD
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


def test_regular_checking():
=======
from pytest import raises
from pathlib import Path
import shutil

from crypto.generate_certificate import (
    generate_certificates,
    check_existing_certficate,
    CA_COMMON_NAME,
)


def prepare_directory():
    path = Path("data/certs")
    if path.exists():
        shutil.rmtree(path)


def test_regular_checking():
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)

    org_name = "Test Organization"
    cn = "Test Common Name"
    generate_certificates(org_name, cn)

    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")

<<<<<<< HEAD
    assert _check_existing_certficate(ca_path, "ca", org_name, CA_COMMON_NAME)
    assert _check_existing_certficate(sign_path, "signer", org_name, cn)

    assert (
        _check_existing_certficate(ca_path, "ca", "123", CA_COMMON_NAME)
        is False
    )
    assert _check_existing_certficate(sign_path, "signer", "123", cn) is False

    assert _check_existing_certficate(ca_path, "ca", org_name, "123") is False
    assert (
        _check_existing_certficate(sign_path, "signer", org_name, "123")
        is False
    )


def test_checking_exceptions():
=======
    assert check_existing_certficate(ca_path, "ca", org_name, CA_COMMON_NAME)
    assert check_existing_certficate(sign_path, "signer", org_name, cn)

    assert check_existing_certficate(ca_path, "ca", "123", CA_COMMON_NAME) == False
    assert check_existing_certficate(sign_path, "signer", "123", cn) == False

    assert check_existing_certficate(ca_path, "ca", org_name, "123") == False
    assert check_existing_certficate(sign_path, "signer", org_name, "123") == False

    prepare_directory()


def test_checking_exceptions():
    prepare_directory()
>>>>>>> d609387 (Updated certificates generating and added tests:)

    org_name = "Test Organization"
    cn = "Test Common Name"
    generate_certificates(org_name, cn)

    ca_path = Path("data/certs/ca")
<<<<<<< HEAD

    with raises(TypeError):
        _check_existing_certficate(ca_path, "signer", 123, CA_COMMON_NAME)

    with raises(TypeError):
        _check_existing_certficate(ca_path, "signer", org_name, 123)

    with raises(ValueError):
        _check_existing_certficate(ca_path, "sign", org_name, CA_COMMON_NAME)
=======
    sign_path = Path("data/certs/sign_certs/cert0")

    with raises(TypeError):
        check_existing_certficate(ca_path, "signer", 123, CA_COMMON_NAME)
        check_existing_certficate(ca_path, "signer", org_name, 123)

    with raises(ValueError):
        check_existing_certficate(ca_path, "sign", org_name, CA_COMMON_NAME)

    prepare_directory
>>>>>>> d609387 (Updated certificates generating and added tests:)
