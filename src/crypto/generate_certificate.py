import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ObjectIdentifier

from crypto.crypto_config import ConfigError, load_config, save_config
from crypto.loading_certificate import _load_certificate, _load_private_key

DOCUMENT_SIGNING_OID = ObjectIdentifier("1.3.6.1.5.5.7.3.36")


def generate_certificates(
    organization_name: str, ca_common_name: str, signing_common_name: str
) -> None:
    """Подготовка CA и выпуск сертификата для подписей.

    Выполняется проверка существующего CA. В случае, если его нет, он
    некорректный или его срок действия истекает менее чем через 365 дней,
    старый CA сертификат и все старые сертификаты подписантов удаляется
    и генерируется новый.

    Далее выполняется выпуск сертификата для подписей, они хранятся в
    директориях ``cert0``, ``cert1``, ... Берется директория сертификата
    с самым большим номером и выпускается сертификат с номером директории
    на 1 больше

    :param organization_name: Имя организации, указывается в поле ``O`` у
        всех сертификатов
    :type organization_name: str
    :param ca_common_name: Имя CA сертификата, указывается в поле ``CN`` в
        CA сертификате
    :type ca_common_name: str
    :param signing_common_name: Имя подписанта, указывается в поле ``CN`` в
        сертификатах для подписей
    :type signing_common_name: str

    :raises TypeError: Выдается, если тип данных у входных параметров
        не строковый
    :raises PermissionError: Выдается, если у кода нет прав на чтение,
        запись и исполнение для каталога существующего CA сертификата
    :raises OSError: Выдается, при ошибке при создании или открытии файла
    :raises ValueError: Если ``CN`` или ``O`` больше 64 символов или значения
        пустые
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """

    if not Path("data").exists() or not Path("data").is_dir():
        Path("data").mkdir()

    certs_path = Path("data/certs/")
    if not certs_path.exists() or not certs_path.is_dir():
        certs_path.mkdir()

    if (
        not isinstance(organization_name, str)
        or not isinstance(ca_common_name, str)
        or not isinstance(signing_common_name, str)
    ):
        raise TypeError("Expected string names")

    if (
        len(ca_common_name) > 64
        or len(signing_common_name) > 64
        or len(organization_name) > 64
    ):
        raise ValueError("Common or Organization name too long")

    save_config(organization_name, ca_common_name, signing_common_name)

    subdirectories = [d.name for d in certs_path.iterdir() if d.is_dir()]
    if "ca" in subdirectories:
        if not os.access(certs_path / "ca", os.R_OK | os.W_OK | os.X_OK):
            raise PermissionError("Incorrect directory permissions")

        if not _check_existing_certficate(certs_path / "ca", "ca"):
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

    generate_signing_cert()


def _generate_ca_cert() -> None:
    """Создание CA сертификатa

    Сертификат, публичный и приватный ключи сохраняются в директорию
    ``data/certs/ca/``. Сертификат выпускается с алгоритмом ECDSA P-256 с
    хэш-функцией SHA-256. Время действия сертификата - 3650 дней.
    Требует заранее созданной директории ``data/certs/ca``.

    :raises OSError: Выдается, если невозможно создать файл или записать
        в него
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """
    try:
        config = load_config()
    except Exception:
        raise ConfigError("Ошибка чтения конфига")

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    name = x509.Name(
        [
            x509.NameAttribute(
                NameOID.ORGANIZATION_NAME, config["organization_name"]
            ),
            x509.NameAttribute(NameOID.COMMON_NAME, config["ca_common_name"]),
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

    ca_path = Path("data/certs/ca/")

    with open(ca_path / "ca.crt", "wb") as f:
        f.write(certificate_data)

    (ca_path / "ca.key").touch(mode=0o600, exist_ok=False)
    with open(ca_path / "ca.key", "wb") as f:
        f.write(private_key_data)

    with open(ca_path / "ca.pub", "wb") as f:
        f.write(public_key_data)


def generate_signing_cert() -> None:
    """Создание сертификата для подписей

    Создает директорию в формате ``data/certs/sign_certs/certN``, где
    N это номер директории. Сертификат с алгоритмом ECDSA P-256 с
    хэш-функцией SHA-256. Подписывается CA сертификатом.
    Требует заранее созданной директории ``data/certs/sign_certs``
    Срок действия сертификата - 365 дней

    :raises OSError: Выдается, если невозможно создать файл или
        записать в него
    :raises FileExistsError: Выдается, если директория certN c
        этим N уже существует
    :raises TypeError: Выдается, если некорректный формат
        публичного ключа в сертификате
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """

    try:
        config = load_config()
    except Exception:
        raise ConfigError("Ошибка чтения конфига")

    sign_certs_path = Path("data/certs/sign_certs/")
    sign_subdirs = [d.name for d in sign_certs_path.iterdir() if d.is_dir()]
    number = -1
    for d in sign_subdirs:
        if re.fullmatch(r"cert\d+", d):
            number = max(int(re.findall(r"cert(\d+)", d)[0]), number)

    number += 1

    cert_path = sign_certs_path / f"cert{number}"
    cert_path.mkdir()

    ca_certificate = _load_certificate(Path("data/certs/ca/ca.crt"))
    ca_private_key = _load_private_key(Path("data/certs/ca/ca.key"))

    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    name = x509.Name(
        [
            x509.NameAttribute(
                NameOID.ORGANIZATION_NAME, config["organization_name"]
            ),
            x509.NameAttribute(
                NameOID.COMMON_NAME, config["signing_common_name"]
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


def _check_existing_certficate(
    cert_path: Path,
    cert_type: str,
    check_future_date: bool = True,
) -> bool:
    """Проверяет корректность сертификата

    Проверяет:

      - Корректность формата данных во файле сертификата
        и файлах приватного и публичного ключей
      - Соответствие публичного ключа в сертификате с
        публичным и приватным ключами из файлов
      - Для CA сертификата проверяет, что он самоподписанный
      - Для сертификатов подписантов проверяет, что они подписаны CA
      - Проверяет правильность полей ``O`` и ``CN``
      - Для CA сертификата проверяет, что он действителен на данный момент
        и будет действителен через год (второй пункт проверяется только
        если в соответствующий аргумент передано ``True``)
      - Для сертификата подписанта проверяет, что он действителен на данный
        момент

    :param cert_path: Путь к директории с файлами сертификата
    :type cert_path: Path
    :param cert_type: Тип сертификата: ``ca`` или ``signer``
    :type cert_type: str
    :param expected_organization_name: Ожидаемое значение в поле ``O``
    :type expected_organization_name: str
    :param expected_common_name: Ожидаемое значение в поле ``CN``
    :type expected_common_name: str
    :param check_future_date: Проверять ли будет ли действителен
        этот сертификат через 365 дней (для проверки CA
        сертификатов), по умолчанию ``True``
    :type check_future_date: bool, optional

    :raises ValueError: Выдает, если ``cert_type`` не равен ``ca`` или
        ``signer``
    :raises ConfigError: При ошибке чтения конфигурационного файла

    :return: ``True``, если все проверки пройдены, иначе ``False``
    :rtype: bool
    """

    try:
        config = load_config()
    except Exception:
        raise ConfigError("Ошибка чтения конфига")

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
            ca_path = Path("data/certs/ca/")
            if not _check_existing_certficate(ca_path, "ca", False):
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

    if (
        not organization_name
        or organization_name[0].value != config["organization_name"]
    ):
        return False

    if is_ca:
        expected_common_name = config["ca_common_name"]
    else:
        expected_common_name = config["signing_common_name"]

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
