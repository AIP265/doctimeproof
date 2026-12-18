import shutil
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from pytest import raises

from doctimeproof.crypto.generate_certificate import generate_certificates
from doctimeproof.crypto.getting_cert_info import (
    get_latest_signing_certificate_info,
)


def test_getting_info_type():
    generate_certificates()
    data = get_latest_signing_certificate_info()
    assert isinstance(data, dict)


def test_getting_info():
    generate_certificates()

    certificate = x509.load_pem_x509_certificate(
        Path("data/certs/sign_certs/cert0/signer.crt").read_bytes()
    )

    assert get_latest_signing_certificate_info() == {
        "serial_number": certificate.serial_number,
        "fingerprint": certificate.fingerprint(hashes.SHA256()).hex(),
        "subject": "Test Signer",
        "issuer": "Test CA",
        "organization_name": "Test Organization",
        "issue_date": certificate.not_valid_before_utc,
        "expiration_date": certificate.not_valid_after_utc,
    }


def test_file_exception():
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()

    generate_certificates()
    shutil.rmtree(Path("data/certs"))
    with raises(FileNotFoundError):
        get_latest_signing_certificate_info()

    generate_certificates()
    old_info = get_latest_signing_certificate_info()
    shutil.rmtree(Path("data/certs/sign_certs/cert0"))

    new_info = get_latest_signing_certificate_info()
    assert new_info != old_info

    new_info_2 = get_latest_signing_certificate_info()
    assert new_info_2 != old_info


def test_skips_invalid_latest_certificate():
    generate_certificates()
    old_info = get_latest_signing_certificate_info()

    generate_certificates()

    Path("data/certs/sign_certs/cert1/signer.crt").write_bytes(
        b"invalid certificate"
    )

    assert get_latest_signing_certificate_info() == old_info
