import re
from datetime import datetime
from pathlib import Path
from typing import TypedDict

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID


class CertificateInfo(TypedDict):
    """Информация о сертификате

    Все ключи обязательны

    :ivar serial_number: Серийный номер сертификата
    :vartype serial_number: int
    :ivar fingerprint: Fingerprint сертификата в SHA-256 в hex формате
    :vartype fingerprint: str
    :ivar subject: Значение поля ``CN`` в сертификате
    :vartype subject: str
    :ivar issuer: Значение поля ``CN`` в сертификате, которым подписан
        данный сертификат
    :vartype issuer: str
    :ivar organization_name: Значение поля ``O`` в сертификате
    :vartype organization_name: str
    :ivar issue_date: Дата начала действия сертификата UTC
    :vartype issue_date: datetime.datetime
    :ivar expiration_date: Дата окончания действия сертификата по UTC
    :vartype expiration_date: datetime.datetime
    """

    serial_number: int
    fingerprint: str
    subject: str
    issuer: str
    organization_name: str
    issue_date: datetime
    expiration_date: datetime


def get_latest_signing_certificate_info() -> CertificateInfo:
    """Получение полей сертификата подписанта

    Возвращает данные сертификата для подписей, берет корректный
    сертификат из ``data/certs/sign_certs`` с самым большим номером
    Возвращает серийный номер, fingerprint, CN, Organization Name,
    дату начала действия сертификата и дату окончания действия
    сертификата

    :returns: Данные сертификата
    :rtype: crypto.loading_certificate.CertificateInfo

    :raises FileNotFoundError: Если директории с сертификатами нет,
        или она пустая, или все сертификаты в ней некорректные
    :raises ValueError: Если формат сертификата после открытия некорректный
        или тип данных у полей ``O`` или ``CN`` некорректный
    :raises OSError: Если возникла ошибка при открытии или чтении файла
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """

    certificate_path = _find_latest_signing_certificate()
    info = _get_certificate_info(certificate_path)
    return info


def _load_certificate(certificate_path: Path) -> x509.Certificate:
    """Загрузка данных сертификата

    Не проверяет, что сертификат уже существует и корректен.

    :param certificate_path: Путь к файлу сертификата
    :type certificate_path: Path

    :returns: сертификат
    :rtype: cryptography.x509.Certificate

    :raises OSError: Если возникла ошибка при открытии или чтении файла
    :raises ValueError: Если в файле некорректный формат сертификата
    """
    with open(certificate_path, "rb") as f:
        certificate_data = f.read()
    certificate = x509.load_pem_x509_certificate(certificate_data)
    return certificate


def _load_private_key(private_key_path: Path) -> ec.EllipticCurvePrivateKey:
    """Загрузка приватного ключа сертификата

    Не проверяет, что сертификат уже существует и корректен.

    :param private_key_path: Путь к приватному ключу сертификата
    :type private_key_path: Path

    :raises TypeError: Выдает, если неправильный тип данных аргумента функции
        или неправильный тип приватного ключа
    :raises OSError: Если возникла ошибка при открытии или чтении файла
    :raises ValueError: Если неверный формат ключа в файле

    :return: Приватный ключ сертификата
    :rtype: ec.EllipticCurvePrivateKey
    """

    if not isinstance(private_key_path, Path):
        raise TypeError("Key path must be Path")
    with open(private_key_path, "rb") as f:
        private_key_data = f.read()
    private_key = serialization.load_pem_private_key(
        private_key_data, password=None
    )
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise TypeError("Expected an EC private key")
    return private_key


def _find_latest_signing_certificate() -> Path:
    """Получение пути к последнему сертификату подписей

    Возвращает путь к корректному сертификату подписанта с самым
    большим номером.

    :returns: Путь к сертификату (к *.crt файлу)
    :rtype: pathlib.Path

    :raises FileNotFoundError: Если директории с сертификатами нет,
        или она пустая, или все сертификаты в ней некорректные
    :raises ConfigError: При ошибке чтения конфигурационного файла

    """
    from crypto.generate_certificate import _check_existing_certficate

    signing_certs_path = Path("data/certs/sign_certs/")
    if not signing_certs_path.exists() or not signing_certs_path.is_dir():
        raise FileNotFoundError(
            "Signing certificate directorty doesn't exists"
        )

    subdirs = []
    for d in signing_certs_path.iterdir():
        if d.is_dir() and re.fullmatch(r"cert\d+", d.name):
            number = re.findall(r"cert(\d+)", d.name)[0]
            subdirs.append([d, int(number)])

    if not subdirs:
        raise FileNotFoundError(
            "No signing certificates in data/certs/sign_certs/"
        )

    subdirs.sort(key=lambda d: (-d[1]))

    certificate_path = signing_certs_path
    for d, number in subdirs:
        if _check_existing_certficate(d, "signer"):
            certificate_path = d
            break
    else:
        raise FileNotFoundError(
            "No correct certificates in data/certs/sign_certs/"
        )
    return certificate_path / "signer.crt"


def _get_certificate_info(certificate_path: Path) -> CertificateInfo:
    """Получение полей сертификата

    Возвращает информацию о сертификате. Необходимо использовать
    после проверки корректности сертификата.

    :param certificate_path: Путь к *.crt файлу
    :type certificate_path: Path

    :raises TypeError: Выдает, если неправильный тип данных аргумента функции
    :raises ValueError: Выдает, если неккоректные поля ``O`` или ``CN`` в
        сертификате или при ошибке загрузки сертификата
    :raises OSError: Выдает, если возникает ошибка при чтении файла

    :returns: Информация о сертификате
    :rtype: CertificateInfo
    """
    if not isinstance(certificate_path, Path):
        raise TypeError("Key path must be Path")
    certificate = _load_certificate(certificate_path)
    serial_number = certificate.serial_number
    fingerprint = certificate.fingerprint(hashes.SHA256()).hex()
    issue_date = certificate.not_valid_before_utc
    expiration_date = certificate.not_valid_after_utc

    cn = certificate.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    org = certificate.subject.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)

    if cn:
        common_name = cn[0].value
        if not isinstance(common_name, str):
            raise ValueError("Incorrect Common Name type")
    else:
        common_name = ""

    if org:
        organization_name = org[0].value
        if not isinstance(organization_name, str):
            raise ValueError("Incorrect Organization Name type")
    else:
        organization_name = ""

    issuer_cn = certificate.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)
    if issuer_cn:
        issuer_common_name = issuer_cn[0].value
        if not isinstance(issuer_common_name, str):
            raise ValueError("Incorrect Common Name type")
    else:
        issuer_common_name = ""

    return {
        "serial_number": serial_number,
        "fingerprint": fingerprint,
        "subject": common_name,
        "issuer": issuer_common_name,
        "issue_date": issue_date,
        "expiration_date": expiration_date,
        "organization_name": organization_name,
    }
