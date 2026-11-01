import shutil
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from pytest import raises

from crypto.generate_certificate import generate_certificates
from crypto.getting_cert_info import get_latest_signing_certificate_info


def test_getting_info_type():
    generate_certificates("Test Organization", "Test CA CN", "Test CN")
    data = get_latest_signing_certificate_info()
    assert isinstance(data, dict)


def test_getting_info():
    generate_certificates("Test Organization", "Test CA CN", "Test CN")

    certificate = x509.load_pem_x509_certificate(
        Path("data/certs/sign_certs/cert0/signer.crt").read_bytes()
    )

    assert get_latest_signing_certificate_info() == {
        "serial_number": certificate.serial_number,
        "fingerprint": certificate.fingerprint(hashes.SHA256()).hex(),
        "subject": "Test CN",
        "issuer": "Test CA CN",
        "organization_name": "Test Organization",
        "issue_date": certificate.not_valid_before_utc,
        "expiration_date": certificate.not_valid_after_utc,
    }


def test_file_exception():
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()

    generate_certificates("Test Organization", "Test CA CN", "Test CN")
    shutil.rmtree(Path("data/certs"))
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()

    generate_certificates("Test Organization", "Test CA CN", "Test CN")
    old_info = get_latest_signing_certificate_info()
    shutil.rmtree(Path("data/certs/sign_certs/cert0"))

    new_info = get_latest_signing_certificate_info()
    assert new_info != old_info

    Path("data/certs/sign_certs/cert0/signing.crt")
    new_info_2 = get_latest_signing_certificate_info()
    assert new_info_2 != old_info


def test_skips_invalid_latest_certificate():
    generate_certificates("Test Organization", "Test CA", "Test Signer")
    old_info = get_latest_signing_certificate_info()

    generate_certificates("Test Organization", "Test CA", "Test Signer")

    Path("data/certs/sign_certs/cert1/signer.crt").write_bytes(
        b"invalid certificate"
    )

    assert get_latest_signing_certificate_info() == old_info
