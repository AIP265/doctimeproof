from pytest import raises, fixture
from pathlib import Path


from crypto.generate_certificate import (
    generate_certificates,
    check_existing_certficate,
    CA_COMMON_NAME,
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

    assert check_existing_certficate(ca_path, "ca", org_name, CA_COMMON_NAME)
    assert check_existing_certficate(sign_path, "signer", org_name, cn)

    assert (
        check_existing_certficate(ca_path, "ca", "123", CA_COMMON_NAME)
        == False
    )
    assert check_existing_certficate(sign_path, "signer", "123", cn) == False

    assert check_existing_certficate(ca_path, "ca", org_name, "123") == False
    assert (
        check_existing_certficate(sign_path, "signer", org_name, "123")
        == False
    )


def test_checking_exceptions():

    org_name = "Test Organization"
    cn = "Test Common Name"
    generate_certificates(org_name, cn)

    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")

    with raises(TypeError):
        check_existing_certficate(ca_path, "signer", 123, CA_COMMON_NAME)

    with raises(TypeError):
        check_existing_certficate(ca_path, "signer", org_name, 123)

    with raises(ValueError):
        check_existing_certficate(ca_path, "sign", org_name, CA_COMMON_NAME)
