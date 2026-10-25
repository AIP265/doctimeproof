from pathlib import Path
import os
import shutil
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes

CA_COMMON_NAME = "Root CA"


def generate_certificates(organization_name: str, common_name: str) -> None:
    certs_path = Path("data/certs/")
    if not certs_path.exists():
        raise FileExistsError("Incorrect certs path")

    if not certs_path.is_dir():
        raise NotADirectoryError("Expected directory path")

    if not isinstance(organization_name, str) or not isinstance(common_name, str):
        raise TypeError("Expected string names")

    subdirectories = [d.name for d in certs_path.iterdir() if d.is_dir()]
    if "ca" in subdirectories:
        if not os.access(certs_path / "ca", os.R_OK | os.W_OK | os.X_OK):
            raise PermissionError("Incorrect directory permissions")

        if not check_existing_certficate(certs_path / "ca", organization_name):
            shutil.rmtree(certs_path / "ca")
            (certs_path / "ca").mkdir()
            generate_ca_cert(organization_name)
    else:
        (certs_path / "ca").mkdir()
        generate_ca_cert(organization_name)


def generate_ca_cert(organization_name: str) -> None:
    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    name = x509.Name(
        [
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, organization_name),
            x509.NameAttribute(NameOID.COMMON_NAME, CA_COMMON_NAME),
        ]
    )

    time_now = datetime.now(timezone.utc)

    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(time_now)
        .not_valid_after(time_now + timedelta(days=3650))
    )

    builder = builder.add_extension(
        x509.BasicConstraints(ca=True, path_length=None), critical=True
    )

    builder = builder.add_extension(
        x509.KeyUsage(
            digital_signature=False,
            content_commitment=False,
            key_encipherment=False,
            key_agreement=False,
            key_cert_sign=True,
            crl_sign=True,
            encipher_only=False,
            decipher_only=False,
            data_encipherment=False,
        ),
        critical=True,
    )

    builder = builder.add_extension(
        x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False
    )
    builder = builder.add_extension(
        x509.AuthorityKeyIdentifier.from_issuer_public_key(public_key), critical=False
    )

    certificate = builder.sign(
        private_key=private_key, algorithm=hashes.SHA256())

    certificate_data = certificate.public_bytes(serialization.Encoding.PEM)
    private_key_data = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_key_data = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    with open("data/certs/ca/ca.crt", "wb") as f:
        f.write(certificate_data)

    with open("data/certs/ca/ca.key", "wb") as f:
        f.write(private_key_data)

    with open("data/certs/ca/ca.pub", "wb") as f:
        f.write(public_key_data)


def generate_signing_cert(
    certs_path: Path, organization_name: str, common_name: str
) -> None: ...


def load_ca_certificate():
    with open("data/certs/ca/ca.crt", "rb") as f:
        certificate_data = f.read()
    certificate = x509.load_pem_x509_certificate(certificate_data)
    return certificate


def check_existing_certficate(
    cert_path: Path,
    expected_organization_name: str,
    expected_common_name: str = CA_COMMON_NAME,
) -> bool:

    try:
        with open(cert_path / "ca.crt", "rb") as f:
            certificate_data = f.read()

        with open(cert_path / "ca.key", "rb") as f:
            private_key_data = f.read()

        with open(cert_path / "ca.pub", "rb") as f:
            public_key_data = f.read()
    except:
        return False

    try:
        certificate = x509.load_pem_x509_certificate(certificate_data)
        private_key = serialization.load_pem_private_key(
            private_key_data, password=None
        )
        public_key = serialization.load_pem_public_key(public_key_data)
        if (
            not isinstance(private_key, ec.EllipticCurvePrivateKey)
            or not isinstance(public_key, ec.EllipticCurvePublicKey)
            or not isinstance(certificate.public_key(), ec.EllipticCurvePublicKey)
        ):
            return False
    except:
        return False

    if (
        not public_key.public_numbers() == private_key.public_key().public_numbers()
        or not certificate.public_key().public_numbers() == public_key.public_numbers()
    ):
        return False

    is_ca = expected_common_name == CA_COMMON_NAME

    if is_ca:
        try:
            certificate.verify_directly_issued_by(certificate)
        except:
            return False

        try:
            ext = certificate.extensions.get_extension_for_class(
                x509.BasicConstraints)
            if not ext.value.ca:
                return False
        except:
            return False
    else:
        try:
            certificate.verify_directly_issued_by(load_ca_certificate())
        except:
            return False

    try:
        ext = certificate.extensions.get_extension_for_class(x509.KeyUsage)
        if is_ca:
            if not ext.value.key_cert_sign:
                return False
        else:
            if not ext.value.digital_signature:
                return False
    except:
        return False

    organization_name = certificate.subject.get_attributes_for_oid(
        NameOID.ORGANIZATION_NAME
    )
    common_name = certificate.subject.get_attributes_for_oid(
        NameOID.COMMON_NAME)

    if (
        not organization_name
        or not common_name
        or organization_name[0].value != expected_organization_name
        or common_name[0].value != expected_common_name
    ):
        return False

    future_date = datetime.now(timezone.utc) + timedelta(365)
    current_date = datetime.now(timezone.utc)

    if not (
        certificate.not_valid_before_utc
        <= future_date
        <= certificate.not_valid_after_utc
    ) or not (
        certificate.not_valid_before_utc
        <= current_date
        <= certificate.not_valid_after_utc
    ):
        return False

    return True
