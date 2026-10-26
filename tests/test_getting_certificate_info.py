import shutil
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from pytest import fixture, raises

from crypto.generate_certificate import generate_certificates
from crypto.loading_certificate import get_latest_signing_certificate_info


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_getting_info_type():
    generate_certificates("Test Organization", "Test CN")
    data = get_latest_signing_certificate_info()
    assert isinstance(data, dict)


def test_getting_info():
    generate_certificates("Test Organization", "Test CN")

    certificate = x509.load_pem_x509_certificate(
        Path("data/certs/sign_certs/cert0/signer.crt").read_bytes()
    )

    assert get_latest_signing_certificate_info() == {
        "serial_number": certificate.serial_number,
        "fingerprint": certificate.fingerprint(hashes.SHA256()).hex(),
        "common_name": "Test CN",
        "organization_name": "Test Organization",
        "issue_date": certificate.not_valid_before_utc,
        "expiration_date": certificate.not_valid_after_utc,
    }


def test_skips_invalid_latest_certificate():
    generate_certificates("Test Organization", "Valid")
    generate_certificates("Test Organization", "Invalid")

    Path("data/certs/sign_certs/cert1/signer.crt").write_bytes(
        b"invalid certificate"
    )

    assert get_latest_signing_certificate_info()["common_name"] == "Valid"


def test_file_exception():
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()

    generate_certificates("Test Organization", "Test CN")
    shutil.rmtree(Path("data/certs/sign_certs/cert0"))
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()
