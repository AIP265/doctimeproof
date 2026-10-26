import re
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs7

from crypto.generate_certificate import _check_existing_certficate
from crypto.loading_certificate import (
    CertificateInfo,
    _get_certificate_info,
    _load_certificate,
    _load_private_key,
)


def get_report_signature(
    report_path: Path, certificate_info: CertificateInfo
) -> Path:
    """Создание цифровой подписи файла

    Создает цифровую подпись данного файла. Сохраняет ее в временный p7s
    файл и возвращает путь к нему.

    :param report_path: Путь к справке, которую нужно подписать
    :param certificate_info: Информация о сертификате, которым
        необходимо подписать справку

    :returns: Путь к временному файлу с подписью справки

    :raises OSError: Выдает, если возникает ошибка при открытии или чтении
        файла
    :raises FileNotFoundError: Если директории с сертификами
            не сузествует, или там нет корректных сертификатов
    """
    signature = _generate_file_signature(report_path, certificate_info)
    with tempfile.NamedTemporaryFile(
        mode="w+b", suffix=".p7s", delete=False
    ) as f:
        f.write(signature)
        path = f.name

    return Path(path)


def _generate_file_signature(
    file_path: Path, certificate_info: CertificateInfo
) -> bytes:
    """Создание подписи для файла

    Находит сертификат по ``certificate_info`` и создает PKCS#7 подпись
    данных в файле.

    :param file_path: Путь к файлу
    :param certificate_info: Информация о требуемом сертификате

    :returns: PKCS#7 подпись в формате DER

    :raises OSError: Выдает, если возникает ошибка при открытии или чтении
        файла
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
    return signature


def _find_signing_certificate_by_info(
    certificate_info: CertificateInfo,
) -> Path:
    """Нахождение сертификата для подписи по известным данным

    Перебирает все сертификаты в ``certs/sign_certs/``, проверяет
    их корректность и сравнивает fingerpring с fingerprint из
    принимаемого аргумента

    :param certificate_info: Информация о сертификате

    :returns: Путь к директории с сертификатом

    :raises FileNotFoundError: Если директории с сертификами
        не сузествует, или там нет корректных сертификатов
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
            _check_existing_certficate(d, "signer", "", "")
            and _get_certificate_info(d / "signer.crt")["fingerprint"]
            == certificate_info["fingerprint"]
        ):
            certificate_path = d
            break
    else:
        raise FileNotFoundError("This certificate doesn't exist")

    return certificate_path
