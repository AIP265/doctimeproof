from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization


def load_ca_certificate() -> x509.Certificate:
    """Загрузка данных CA сертификата

    Не проверяет, что сертификат уже существует и корректен.

    :returns: CA сертификат
    :rtype: cryptography.x509.Certificate
    """
    with open("data/certs/ca/ca.crt", "rb") as f:
        certificate_data = f.read()
    certificate = x509.load_pem_x509_certificate(certificate_data)
    return certificate


def load_ca_private_key() -> ec.EllipticCurvePrivateKey:
    """Загрузка приватного ключа CA сертификата

    Не проверяет, что сертификат уже существует и корректен.

    :returns: Приватный ключ CA сертификата
    :rtype: cryptography.hazmat.primitives.asymmetric.ec.EllipticCurvePrivateKey
    """
    with open("data/certs/ca/ca.key", "rb") as f:
        private_key_data = f.read()
    private_key = serialization.load_pem_private_key(
        private_key_data, password=None)
    if not isinstance(private_key, ec.EllipticCurvePrivateKey):
        raise TypeError("Expected an EC private key")
    return private_key
