import re
from pathlib import Path

from asn1crypto import cms, tsp
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import pkcs7

from crypto.generate_certificate import _check_existing_certficate
from crypto.getting_cert_info import CertificateInfo, _get_certificate_info
from crypto.loading_certificate import _load_certificate, _load_private_key


def get_report_signature(
    report_path: Path, certificate_info: CertificateInfo
) -> Path:
    """Создание цифровой подписи файла

    Создает цифровую подпись данного файла. Сохраняет ее в ту же
    директорию, где лежит файл, с таким же названием с добавлением
    расширения p7s.

    :param report_path: Путь к справке, которую нужно подписать
    :type report_path: Path
    :param certificate_info: Информация о сертификате, которым
        необходимо подписать справку
    :type certificate_info: CertificateInfo

    :return: Путь к файлу с подписью справки
    :rtype: Path

    :raises OSError: Выдает, если возникает ошибка при открытии или чтении
        файла, а также при ошибке в записи в файл
    :raises FileNotFoundError: Если директории с сертификатами
        не существует, или там нет корректных сертификатов
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """

    signature = _generate_file_signature(report_path, certificate_info)
    signature_path = report_path.with_name(report_path.name + ".p7s")
    signature_path.write_bytes(signature)

    return signature_path


def _generate_file_signature(
    file_path: Path, certificate_info: CertificateInfo
) -> bytes:
    """Создание подписи для файла

    Находит сертификат по ``certificate_info`` и создает PKCS#7 подпись
    данных в файле.

    :param file_path: Путь к файлу
    :type file_path: Path
    :param certificate_info: Информация о требуемом сертификате
    :type certificate_info: CertificateInfo
    :return: PKCS#7 подпись в формате DER
    :rtype: bytes

    :raises OSError: Выдает, если возникает ошибка при открытии или чтении
        файла
    :raises FileNotFoundError: Если директории с сертификатами
        не существует, или там нет корректных сертификатов
    :raises ConfigError: При ошибке чтения конфигурационного файла
    """
    certificate_path = _find_signing_certificate_by_info(certificate_info)

    file_data = file_path.read_bytes()
    certificate = _load_certificate(certificate_path / "signer.crt")
    private_key = _load_private_key(certificate_path / "signer.key")

    signature = (
        pkcs7.PKCS7SignatureBuilder()
        .set_data(file_data)
        .add_signer(certificate, private_key, hashes.SHA256())
        .sign(
            serialization.Encoding.DER,
            [pkcs7.PKCS7Options.DetachedSignature, pkcs7.PKCS7Options.Binary],
        )
    )
    signature = _add_signing_certificate_v2(
        signature, certificate, private_key
    )
    return signature


def _find_signing_certificate_by_info(
    certificate_info: CertificateInfo,
) -> Path:
    """Нахождение сертификата для подписи по известным данным

    Перебирает все сертификаты в ``data/certs/sign_certs/``, проверяет
    их корректность и сравнивает fingerprint с fingerprint из
    принимаемого аргумента

    :param certificate_info: Информация о сертификате
    :type certificate_info: CertificateInfo

    :raises FileNotFoundError: Если директории с сертификатами
        не существует, или там нет корректных сертификатов
    :raises ConfigError: При ошибке чтения конфигурационного файла

    :return: Путь к директории с сертификатом
    :rtype: Path
    """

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
        if (
            _check_existing_certficate(d, "signer")
            and _get_certificate_info(d / "signer.crt")["fingerprint"]
            == certificate_info["fingerprint"]
        ):
            certificate_path = d
            break
    else:
        raise FileNotFoundError("This certificate doesn't exist")

    return certificate_path


def _add_signing_certificate_v2(
    signature: bytes,
    certificate: x509.Certificate,
    private_key: ec.EllipticCurvePrivateKey,
) -> bytes:
    """Добавление Signing Certificate V2

    Добавляет в подпись подписанный атрибут с SHA-256 хэшом
    сертификата и заново вычисляет подпись. Подпись обязательно должна
    быть подписана корректным подписантом и не иметь
    атрибута Signing Certificate V2. Функция это не проверяет.

    :param signature: Подпись в DER формате
    :type signature: bytes
    :param certificate: Сертификат подписанта
    :type certificate: x509.Certificate
    :param private_key: Приватный ключ подписанта
    :type private_key: ec.EllipticCurvePrivateKey

    :return: Подпись с добавленным атрибутом
    :rtype: bytes
    """
    container = cms.ContentInfo.load(signature)
    signer = container["content"]["signer_infos"][0]

    attrs = signer["signed_attrs"]
    attrs.append(
        cms.CMSAttribute(
            {
                "type": "signing_certificate_v2",
                "values": [
                    tsp.SigningCertificateV2(
                        {
                            "certs": [
                                {
                                    "hash_algorithm": {"algorithm": "sha256"},
                                    "cert_hash": certificate.fingerprint(
                                        hashes.SHA256()
                                    ),
                                }
                            ]
                        }
                    )
                ],
            }
        )
    )
    signer["signature"] = private_key.sign(
        attrs.untag().dump(), ec.ECDSA(hashes.SHA256())
    )

    return container.dump()
