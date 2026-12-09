import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from config import config, get_full_certificate_config
from doctimeproof.crypto.checking_certificate import (
    DOCUMENT_SIGNING_OID,
    _check_certficate,
)
from doctimeproof.crypto.loading_certificate import (
    _load_certificate,
    _load_private_key,
)


def generate_certificates() -> None:
    """Подготовка CA и выпуск сертификата для подписей.

    Выполняется проверка существующего CA. В случае, если его нет, он
    некорректный или его срок действия истекает менее чем через 365
    дней, старый CA сертификат и все старые сертификаты подписантов
    удаляется и генерируется новый.

    Далее выполняется выпуск сертификата для подписей, они хранятся в
    директориях ``cert0``, ``cert1``, ... Берется директория сертификата
    с самым большим номером и выпускается сертификат с номером
    директории на 1 больше

    :raises PermissionError: Выдается, если у кода нет прав на чтение,
        запись и исполнение для каталога существующего CA сертификата
    :raises OSError: Выдается, при ошибке при создании или открытии
        файла
    :raises ValueError: Если ``CN`` или ``O`` больше 64 байтов или
        значения пустые
    """

    certs_path = config.general.data_folder / Path("certs/")
    certs_path.mkdir(parents=True, exist_ok=True)

    certs_fields = get_full_certificate_config()
    certs_fields = {
        "O": certs_fields.organization_name,
        "CA CN": certs_fields.ca_common_name,
        "Signing CN": certs_fields.signing_common_name,
    }
    for name, field in certs_fields.items():
        if not field.strip():
            raise ValueError(f"{name} must not be empty")
        if len(field.encode("utf-8")) > 64:
            raise ValueError(f"{name} is longer than 64 bytes")

    subdirectories = [d.name for d in certs_path.iterdir() if d.is_dir()]
    if "ca" in subdirectories:
        if not os.access(certs_path / "ca", os.R_OK | os.W_OK | os.X_OK):
            raise PermissionError("Incorrect directory permissions")

        if not _check_certficate(certs_path / "ca", "ca"):
            shutil.rmtree(certs_path / "ca")
            if (certs_path / "sign_certs").exists() and (
                certs_path / "sign_certs"
            ).is_dir():
                shutil.rmtree(certs_path / "sign_certs")

            (certs_path / "ca").mkdir()
            _generate_ca_cert()
    else:
        if (certs_path / "sign_certs").exists() and (
            certs_path / "sign_certs"
        ).is_dir():
            shutil.rmtree(certs_path / "sign_certs")
        (certs_path / "ca").mkdir()
        _generate_ca_cert()

    sign_certs_path = certs_path / "sign_certs"
    sign_certs_path.mkdir(exist_ok=True)

    _generate_signing_cert()


def _generate_ca_cert() -> None:
    """Создание CA сертификатa

    Сертификат, публичный и приватный ключи сохраняются в директорию
    ``certs/ca/``. Сертификат выпускается с алгоритмом ECDSA P-256 с
    хэш-функцией SHA-256. Время действия сертификата - 3650 дней.
    Требует заранее созданной директории ``certs/ca``.

    :raises OSError: Выдается, если невозможно создать файл или записать
        в него
    """

    cert_fields = get_full_certificate_config()

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    name = x509.Name(
        [
            x509.NameAttribute(
                NameOID.ORGANIZATION_NAME, cert_fields.organization_name
            ),
            x509.NameAttribute(
                NameOID.COMMON_NAME, cert_fields.ca_common_name
            ),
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
        x509.BasicConstraints(ca=True, path_length=0), critical=True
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
        x509.AuthorityKeyIdentifier.from_issuer_public_key(public_key),
        critical=False,
    )

    certificate = builder.sign(
        private_key=private_key, algorithm=hashes.SHA256()
    )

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

    ca_path = config.general.data_folder / Path("certs/ca/")

    with open(ca_path / "ca.crt", "wb") as f:
        f.write(certificate_data)

    (ca_path / "ca.key").touch(mode=0o600, exist_ok=False)
    with open(ca_path / "ca.key", "wb") as f:
        f.write(private_key_data)

    with open(ca_path / "ca.pub", "wb") as f:
        f.write(public_key_data)


def _generate_signing_cert() -> None:
    """Создание сертификата для подписей

    Создает директорию в формате ``certs/sign_certs/certN``, где
    N это номер директории. Сертификат с алгоритмом ECDSA P-256 с
    хэш-функцией SHA-256. Подписывается CA сертификатом.
    Требует заранее созданной директории ``certs/sign_certs``
    Срок действия сертификата - 365 дней

    :raises OSError: Выдается, если невозможно создать файл или
        записать в него
    :raises TypeError: Выдается, если некорректный формат
        публичного ключа в сертификате
    """

    certs_path = config.general.data_folder / Path("certs/")
    sign_certs_path = certs_path / Path("sign_certs/")
    sign_subdirs = [d.name for d in sign_certs_path.iterdir() if d.is_dir()]
    number = -1
    for d in sign_subdirs:
        if re.fullmatch(r"cert\d+", d):
            number = max(int(re.findall(r"cert(\d+)", d)[0]), number)

    number += 1

    cert_path = sign_certs_path / f"cert{number}"
    cert_path.mkdir()

    ca_certificate = _load_certificate(certs_path / Path("ca/ca.crt"))
    ca_private_key = _load_private_key(certs_path / Path("ca/ca.key"))

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    cert_fields = get_full_certificate_config()

    name = x509.Name(
        [
            x509.NameAttribute(
                NameOID.ORGANIZATION_NAME, cert_fields.organization_name
            ),
            x509.NameAttribute(
                NameOID.COMMON_NAME, cert_fields.signing_common_name
            ),
        ]
    )

    time_now = datetime.now(timezone.utc)

    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(ca_certificate.subject)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        .not_valid_before(time_now)
        .not_valid_after(time_now + timedelta(days=365))
    )

    builder = builder.add_extension(
        x509.BasicConstraints(ca=False, path_length=None), critical=True
    )
    builder = builder.add_extension(
        x509.KeyUsage(
            digital_signature=True,
            content_commitment=True,
            key_encipherment=False,
            key_agreement=False,
            key_cert_sign=False,
            crl_sign=False,
            encipher_only=False,
            decipher_only=False,
            data_encipherment=False,
        ),
        critical=True,
    )

    builder = builder.add_extension(
        x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False
    )

    cert_public_key = ca_certificate.public_key()
    if not isinstance(cert_public_key, ec.EllipticCurvePublicKey):
        raise TypeError("Incorrect public key type")

    builder = builder.add_extension(
        x509.AuthorityKeyIdentifier.from_issuer_public_key(cert_public_key),
        critical=False,
    )

    builder = builder.add_extension(
        x509.ExtendedKeyUsage([DOCUMENT_SIGNING_OID]), critical=False
    )

    signer_certificate = builder.sign(
        private_key=ca_private_key, algorithm=hashes.SHA256()
    )
    certificate_data = signer_certificate.public_bytes(
        serialization.Encoding.PEM
    )
    private_key_data = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_key_data = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    with open(cert_path / "signer.crt", "wb") as f:
        f.write(certificate_data)

    (cert_path / "signer.key").touch(mode=0o600, exist_ok=False)
    with open(cert_path / "signer.key", "wb") as f:
        f.write(private_key_data)

    with open(cert_path / "signer.pub", "wb") as f:
        f.write(public_key_data)
