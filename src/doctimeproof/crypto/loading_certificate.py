from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def _load_certificate(certificate_path: Path) -> x509.Certificate:
    """Загрузка данных сертификата.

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
    """Загрузка приватного ключа сертификата.

    Не проверяет, что сертификат уже существует и корректен.

    :param private_key_path: Путь к приватному ключу сертификата
    :type private_key_path: Path

    :return: Приватный ключ сертификата
    :rtype: ec.EllipticCurvePrivateKey

    :raises TypeError: Выдает, если неправильный тип данных аргумента
        функции или неправильный тип приватного ключа
    :raises OSError: Если возникла ошибка при открытии или чтении файла
    :raises ValueError: Если неверный формат ключа в файле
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
