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

    org_name = "Test Organization"
    cn = "Test Common Name"
    generate_certificates(org_name, cn)

    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")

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

    org_name = "Test Organization"
    cn = "Test Common Name"
    generate_certificates(org_name, cn)

    ca_path = Path("data/certs/ca")

    with raises(TypeError):
        _check_existing_certficate(ca_path, "signer", 123, CA_COMMON_NAME)

    with raises(TypeError):
        _check_existing_certficate(ca_path, "signer", org_name, 123)

    with raises(ValueError):
        _check_existing_certficate(ca_path, "sign", org_name, CA_COMMON_NAME)
