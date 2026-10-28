import hmac
from pathlib import Path

from asn1crypto import cms
from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from crypto.loading_certificate import _load_certificate
from db.hashing import calculate_hash


def verify_signature(report_path: Path, signature_path: Path) -> bool:
    """Верификация PKCS#7 подписи к справке

    Проверяет, что подпись корректна, выдана действительно на эту справку
    и подписана сертификатом подписанта, который подписан CA проекта.
    Срок действия сертификатов не проверяется.

    :param report_path: Путь к файлу со справкой
    :type report_path: Path
    :param signature_path: Путь к файлу с PKCS#7 подписью
    :type signature_path: Path

    :return: Корректность подписи
    :rtype: bool

    :raises TypeError: Если какой-то из принятых аргументов неправильного
        типа
    :raises FileNotFoundError: Если файла с подписью или справкой нет
    """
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
            return False

        signed_data = container["content"]
        content = signed_data["encap_content_info"]

        if content["content_type"].native != "data":
            return False

        if content["content"].native is not None:
            return False

        signers = signed_data["signer_infos"]
        if len(signers) != 1:
            return False

        signer = signers[0]
        if signer["digest_algorithm"]["algorithm"].native != "sha256":
            return False

        if signer["signature_algorithm"]["algorithm"].native != "sha256_ecdsa":
            return False

        sid = signer["sid"]
        if sid.name != "issuer_and_serial_number":
            return False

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
            return False

        if not isinstance(signer_certificate, x509.Certificate):
            return False

        public_key = signer_certificate.public_key()
        if not isinstance(public_key, ec.EllipticCurvePublicKey):
            return False

        ca_cert_path = Path("data/certs/ca/ca.crt")
        ca_certificate = _load_certificate(ca_cert_path)

        signer_certificate.verify_directly_issued_by(ca_certificate)

        signed_attributes = signer["signed_attrs"]
        if not signed_attributes.native:
            return False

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
            return False

        expected_hash = get_uniq_signed_attr("message_digest")
        if not isinstance(expected_hash, bytes):
            return False

        if not hmac.compare_digest(expected_hash, calculate_hash(report_path)):
            return False

        public_key.verify(
            signer["signature"].native,
            signed_attributes.untag().dump(),
            ec.ECDSA(hashes.SHA256()),
        )

    except (ValueError, InvalidSignature, KeyError):
        return False

    return True
