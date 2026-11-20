import shutil
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from pytest import raises

import config as app_config
from crypto.checking_certificate import _check_existing_certficate
from crypto.generate_certificate import (
    _generate_ca_cert,
    _load_certificate,
    _load_private_key,
    generate_certificates,
)


def create_test_ca():
    path = Path("data")
    path.mkdir(exist_ok=True)
    path = path / "certs"
    path.mkdir(exist_ok=True)
    path = path / "ca"
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()
    _generate_ca_cert()


def test_private_key_type():

    create_test_ca()
    private_key = _load_private_key(Path("data/certs/ca/ca.key"))
    assert isinstance(private_key, ec.EllipticCurvePrivateKey)


def test_certificate_type():
    create_test_ca()
    certificate = _load_certificate(Path("data/certs/ca/ca.crt"))
    assert isinstance(certificate, x509.Certificate)


def test_public_key_equal():
    create_test_ca()
    private_key = _load_private_key(Path("data/certs/ca/ca.key"))
    certificate = _load_certificate(Path("data/certs/ca/ca.crt"))
    assert (
        certificate.public_key().public_numbers()
        == private_key.public_key().public_numbers()
    )


def test_certificate_format():
    create_test_ca()
    assert _check_existing_certficate(Path("data/certs/ca"), "ca")


def test_os_error():
    with raises(OSError):
        path = Path("data")
        if path.exists():
            shutil.rmtree(path)
        _generate_ca_cert()


def test_signer_authority_key_identifier():
    generate_certificates()

    ca = _load_certificate(Path("data/certs/ca/ca.crt"))
    signer = _load_certificate(Path("data/certs/sign_certs/cert0/signer.crt"))

    actual = signer.extensions.get_extension_for_class(
        x509.AuthorityKeyIdentifier
    ).value

    expected = x509.AuthorityKeyIdentifier.from_issuer_public_key(
        ca.public_key()
    )

    assert actual.key_identifier == expected.key_identifier


def test_signer_keys_match():
    generate_certificates()

    signer = _load_certificate(Path("data/certs/sign_certs/cert0/signer.crt"))

    private_key = serialization.load_pem_private_key(
        (Path("data/certs/sign_certs/cert0/signer.key")).read_bytes(),
        password=None,
    )
    public_key = serialization.load_pem_public_key(
        (Path("data/certs/sign_certs/cert0/signer.pub")).read_bytes()
    )

    assert (
        signer.public_key().public_numbers()
        == private_key.public_key().public_numbers()
        == public_key.public_numbers()
    )


def test_regenerates_corrupted_ca(monkeypatch):
    generate_certificates()

    old_ca_bytes = (Path("data/certs/ca/ca.crt")).read_bytes()
    old_signer_bytes = (
        Path("data/certs/sign_certs/cert0/signer.crt")
    ).read_bytes()

    (Path("data/certs/ca/ca.crt")).write_bytes(b"corrupted certificate")

    monkeypatch.setattr(
        app_config.config,
        "certificate",
        app_config.CertificateConfig(
            ca_common_name="Test CA", signing_common_name="New Signer"
        ),
    )
    generate_certificates()

    assert (Path("data/certs/ca/ca.crt")).read_bytes() != old_ca_bytes
    assert (
        Path("data/certs/sign_certs/cert0/signer.crt")
    ).read_bytes() != old_signer_bytes

    new_ca = _load_certificate(Path("data/certs/ca/ca.crt"))
    new_signer = _load_certificate(
        Path("data/certs/sign_certs/cert0/signer.crt")
    )
    new_signer.verify_directly_issued_by(new_ca)

    assert _check_existing_certficate(
        Path("data/certs/sign_certs/cert0"),
        "signer",
    )


def test_checking_certificate_fields(monkeypatch):
    corrupted_names = ["", " " * 10, "a" * 65]
    monkeypatch.setattr(
        app_config.config,
        "certificate",
        app_config.CertificateConfig(
            ca_common_name="Test CA", signing_common_name="New Signer"
        ),
    )
    for name in corrupted_names:
        with raises(ValueError):
            monkeypatch.setattr(
                app_config.config,
                "certificate",
                app_config.CertificateConfig(
                    ca_common_name=name, signing_common_name="New Signer"
                ),
            )
            generate_certificates()

    for name in corrupted_names:
        with raises(ValueError):
            monkeypatch.setattr(
                app_config.config,
                "certificate",
                app_config.CertificateConfig(
                    ca_common_name="Test CA", signing_common_name=name
                ),
            )
            generate_certificates()
