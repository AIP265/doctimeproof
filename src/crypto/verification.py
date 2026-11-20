import hmac
import tempfile
from datetime import datetime
from pathlib import Path

from asn1crypto import tsp  # noqa: F401
from asn1crypto import cms
from cryptography import x509
from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from config import config
from crypto.checking_certificate import _check_existing_certficate
from crypto.getting_cert_info import CertificateInfo, _get_certificate_info
from crypto.loading_certificate import _load_certificate
from db.hashing import calculate_hash


def verify_signature(
    report_path: Path, signature_path: Path
) -> tuple[bool, str, CertificateInfo | None]:
    """Верификация PKCS#7 подписи к справке

    Проверяет, что подпись корректна, выдана действительно на эту справку
    и подписана сертификатом подписанта, который подписан CA проекта.

    У подписи должен быть 1 подписант. Поддерживается алгоритм ECDSA/SHA-256
    и DER формат хранения подписи. Также обязательно проверяются поля
    ``signing_time`` и ``signingCertificateV2``, также проверяется
    был ли сертификат действующим в момент подписания

    :param report_path: Путь к файлу со справкой
    :type report_path: Path
    :param signature_path: Путь к файлу с PKCS#7
    :type signature_path: Path

    :raises TypeError: Если какой-то из принятых аргументов неправильного
        типа
    :raises FileNotFoundError: Если файла с подписью или справкой нет, а
        также при отсутствии CA сертификата
    :raises OSError: Если возникает ошибка при чтении или работе с
        файлами

    :return: Кортеж, первое значение - успешность или неуспешность
        верификации. Второе значение пояснение, все пояснения:

        - ``Некорректная подпись``
        - ``Хэш файла не совпадает с хэшом в подписи``
        - ``Подпись выдана некорректным сертификатом``
        - ``Верификация успешна``
        - ``Сертификат был недействительным на момент подписи``

        Третье значение - Информация о сертификате подписанта, которым
        создана подпись, если первое значение ``False``, то последнее -
        ``None``
    :rtype: tuple[bool, str, CertificateInfo | None]
    """

    INCORRECT_SIGNATURE = (False, "Некорректная подпись", None)

    if not isinstance(report_path, Path) or not isinstance(
        signature_path, Path
    ):
        raise TypeError("Files pathes must be Path")

    if not report_path.exists() or not report_path.is_file():
        raise FileNotFoundError("Report file doesn't exist")

    if not signature_path.exists() or not signature_path.is_file():
        raise FileNotFoundError("Signature file doesn't exist")

    try:
        container = cms.ContentInfo.load(
            signature_path.read_bytes(), strict=True
        )
        if container["content_type"].native != "signed_data":
            return INCORRECT_SIGNATURE

        signed_data = container["content"]
        if not isinstance(signed_data, cms.SignedData):
            return INCORRECT_SIGNATURE

        content = signed_data["encap_content_info"]
        if not isinstance(
            content, (cms.ContentInfo, cms.EncapsulatedContentInfo)
        ):
            return INCORRECT_SIGNATURE

        if content["content_type"].native != "data":
            return INCORRECT_SIGNATURE

        if content["content"].native is not None:
            return INCORRECT_SIGNATURE

        signers = signed_data["signer_infos"]
        if not isinstance(signers, cms.SignerInfos) or len(signers) != 1:
            return INCORRECT_SIGNATURE

        signer = signers[0]
        if signer["digest_algorithm"]["algorithm"].native != "sha256":
            return INCORRECT_SIGNATURE

        if signer["signature_algorithm"]["algorithm"].native != "sha256_ecdsa":
            return INCORRECT_SIGNATURE

        sid = signer["sid"]
        if sid.name != "issuer_and_serial_number":
            return INCORRECT_SIGNATURE

        signer_id = sid.chosen
        signer_certificate = None

        for item in signed_data["certificates"]:
            if item.name != "certificate":
                continue

            certificate = item.chosen

            if (
                certificate.serial_number == signer_id["serial_number"].native
                and certificate.issuer.dump() == signer_id["issuer"].dump()
            ):
                signer_certificate = x509.load_der_x509_certificate(
                    certificate.dump()
                )
                break

        if signer_certificate is None:
            return INCORRECT_SIGNATURE

        if not isinstance(signer_certificate, x509.Certificate):
            return INCORRECT_SIGNATURE

        public_key = signer_certificate.public_key()
        if not isinstance(public_key, ec.EllipticCurvePublicKey):
            return INCORRECT_SIGNATURE

        ca_cert_path = config.general.data_folder / Path("certs/ca")
        if not _check_existing_certficate(ca_cert_path, "ca"):
            raise FileNotFoundError("Не найден корректный CA сертификат")
        ca_cert_path = ca_cert_path / "ca.crt"
        ca_certificate = _load_certificate(ca_cert_path)

        try:
            signer_certificate.verify_directly_issued_by(ca_certificate)
        except (InvalidSignature, ValueError):
            return (False, "Подпись выдана некорректным сертификатом", None)

        signed_attributes = signer["signed_attrs"]
        if not signed_attributes.native:
            return INCORRECT_SIGNATURE

        def get_uniq_signed_attr(name: str):
            matches = [
                attr
                for attr in signed_attributes
                if attr["type"].native == name
            ]

            if len(matches) != 1 or len(matches[0]["values"]) != 1:
                raise ValueError("Invalid attributes")

            return matches[0]["values"][0].native

        if get_uniq_signed_attr("content_type") != "data":
            return INCORRECT_SIGNATURE

        expected_hash = get_uniq_signed_attr("message_digest")
        if not isinstance(expected_hash, bytes):
            return INCORRECT_SIGNATURE

        signing_time = get_uniq_signed_attr("signing_time")
        if not isinstance(signing_time, datetime):
            return INCORRECT_SIGNATURE

        if not hmac.compare_digest(expected_hash, calculate_hash(report_path)):
            return (False, "Хэш файла не совпадает с хэшом в подписи", None)

        signing_certificate_v2 = get_uniq_signed_attr("signing_certificate_v2")
        certs = signing_certificate_v2["certs"]
        if not certs:
            return INCORRECT_SIGNATURE

        cert = certs[0]
        if cert["hash_algorithm"]["algorithm"] != "sha256":
            return INCORRECT_SIGNATURE

        expected_cert_hash = cert["cert_hash"]
        if not isinstance(expected_cert_hash, bytes):
            return INCORRECT_SIGNATURE

        cert_hash = signer_certificate.fingerprint(hashes.SHA256())

        if not hmac.compare_digest(expected_cert_hash, cert_hash):
            return (
                False,
                "Подпись выдана некорректным сертификатом",
                None,
            )

        public_key.verify(
            signer["signature"].native,
            signed_attributes.untag().dump(),
            ec.ECDSA(hashes.SHA256()),
        )

        if not (
            signer_certificate.not_valid_before_utc
            <= signing_time
            <= signer_certificate.not_valid_after_utc
        ):
            return (
                False,
                "Сертификат был недействительным на момент подписи",
                None,
            )

    except (
        ValueError,
        KeyError,
        InvalidSignature,
        UnsupportedAlgorithm,
        x509.InvalidVersion,
    ):
        return INCORRECT_SIGNATURE

    with tempfile.TemporaryDirectory() as directory:
        certificate_data = signer_certificate.public_bytes(
            serialization.Encoding.PEM
        )
        cert_path = Path(directory) / "cert.crt"
        cert_path.write_bytes(certificate_data)
        cert_info = _get_certificate_info(cert_path)

    return (True, "Верификация успешна", cert_info)
