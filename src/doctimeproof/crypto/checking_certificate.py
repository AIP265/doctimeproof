from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ObjectIdentifier

from config import config, get_full_certificate_config
from doctimeproof.crypto.loading_certificate import _load_certificate

DOCUMENT_SIGNING_OID = ObjectIdentifier("1.3.6.1.5.5.7.3.36")


def _check_certficate(
    cert_path: Path,
    cert_type: str,
    check_future_date: bool = True,
) -> bool:
    """Проверяет корректность сертификата.

    Проверяет:

      - Корректность формата данных во файле сертификата
        и файлах приватного и публичного ключей
      - Соответствие публичного ключа в сертификате с
        публичным и приватным ключами из файлов
      - Для CA сертификата проверяет, что он самоподписанный
      - Для сертификатов подписантов проверяет, что они подписаны CA
      - Проверяет правильность полей ``O`` и ``CN``
      - Для CA сертификата проверяет, что он действителен на данный
        момент и будет действителен через год (второй пункт
        проверяется только если в соответствующий аргумент передано
        ``True``)
      - Для сертификата подписанта проверяет, что он действителен на
        данный момент

    :param cert_path: Путь к директории с файлами сертификата
    :type cert_path: Path
    :param cert_type: Тип сертификата: ``ca`` или ``signer``
    :type cert_type: str
    :param check_future_date: Проверять ли будет ли действителен
        этот сертификат через 365 дней (для проверки CA
        сертификатов), по умолчанию ``True``
    :type check_future_date: bool, optional

    :return: ``True``, если все проверки пройдены, иначе ``False``
    :rtype: bool

    :raises ValueError: Выдает, если ``cert_type`` не равен ``ca`` или
        ``signer``
    """
    if cert_type not in ("ca", "signer"):
        raise ValueError("cert_type must be 'ca' or 'signer'")

    try:
        with open(cert_path / f"{cert_type}.crt", "rb") as f:
            certificate_data = f.read()

        with open(cert_path / f"{cert_type}.key", "rb") as f:
            private_key_data = f.read()

        with open(cert_path / f"{cert_type}.pub", "rb") as f:
            public_key_data = f.read()
    except OSError:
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
            or not isinstance(
                certificate.public_key(), ec.EllipticCurvePublicKey
            )
        ):
            return False
    except Exception:
        return False

    cert_public_key = certificate.public_key()
    if not isinstance(cert_public_key, ec.EllipticCurvePublicKey):
        return False

    if not isinstance(cert_public_key.curve, ec.SECP256R1):
        return False

    if (
        not public_key.public_numbers()
        == private_key.public_key().public_numbers()
        or not cert_public_key.public_numbers() == public_key.public_numbers()
    ):
        return False

    try:
        usage = certificate.extensions.get_extension_for_class(
            x509.BasicConstraints
        )
        is_ca = usage.value.ca
    except Exception:
        return False

    if is_ca != (cert_type == "ca"):
        return False

    if is_ca:
        try:
            certificate.verify_directly_issued_by(certificate)
        except (InvalidSignature, ValueError, TypeError):
            return False
    else:
        try:
            ca_path = config.general.data_folder / Path("certs/ca")
            if not _check_certficate(ca_path, "ca", False):
                return False
            certificate.verify_directly_issued_by(
                _load_certificate(ca_path / "ca.crt")
            )
        except (InvalidSignature, ValueError, TypeError):
            return False

    try:
        usage = certificate.extensions.get_extension_for_class(
            x509.KeyUsage
        ).value
        if is_ca:
            if not usage.key_cert_sign:
                return False
        else:
            if (
                not usage.digital_signature
                or usage.key_cert_sign
                or usage.crl_sign
            ):
                return False
    except Exception:
        return False

    organization_name = certificate.subject.get_attributes_for_oid(
        NameOID.ORGANIZATION_NAME
    )
    common_name = certificate.subject.get_attributes_for_oid(
        NameOID.COMMON_NAME
    )

    cert_fields = get_full_certificate_config()

    if (
        not organization_name
        or organization_name[0].value != cert_fields.organization_name
    ):
        return False

    if is_ca:
        expected_common_name = cert_fields.ca_common_name
    else:
        expected_common_name = cert_fields.signing_common_name

    if expected_common_name and (
        not common_name or common_name[0].value != expected_common_name
    ):
        return False

    if not is_ca:
        try:
            eku = certificate.extensions.get_extension_for_class(
                x509.ExtendedKeyUsage
            ).value
        except x509.ExtensionNotFound:
            return False

        if DOCUMENT_SIGNING_OID not in eku:
            return False

    future_date = datetime.now(timezone.utc) + timedelta(365)
    current_date = datetime.now(timezone.utc)

    if (
        is_ca
        and check_future_date
        and (
            not (
                certificate.not_valid_before_utc
                <= future_date
                <= certificate.not_valid_after_utc
            )
        )
    ):
        return False

    if not (
        certificate.not_valid_before_utc
        <= current_date
        <= certificate.not_valid_after_utc
    ):
        return False

    return True
