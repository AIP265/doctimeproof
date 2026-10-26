import re
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs7

from crypto.generate_certificate import check_existing_certficate
from crypto.loading_certificate import (
    CertificateInfo,
    get_certificate_info,
    load_certificate,
    load_private_key,
)


def get_report_signature(
    report_path: Path, certificate_info: CertificateInfo
) -> Path:
    signature = generate_file_signature(report_path, certificate_info)
    with tempfile.NamedTemporaryFile(
        mode="w+b", suffix=".p7s", delete=False
    ) as f:
        f.write(signature)
        path = f.name

    return Path(path)


def generate_file_signature(
    file_path: Path, certificate_info: CertificateInfo
) -> bytes:
    certificate_path = find_signing_certificate_by_info(certificate_info)

    file_data = file_path.read_bytes()
    certificate = load_certificate(certificate_path / "signer.crt")
    private_key = load_private_key(certificate_path / "signer.key")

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


def find_signing_certificate_by_info(
    certificate_info: CertificateInfo,
) -> Path:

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
            check_existing_certficate(d, "signer", "", "")
            and get_certificate_info(d / "signer.crt")["fingerprint"]
            == certificate_info["fingerprint"]
        ):
            certificate_path = d
            break
    else:
        raise FileNotFoundError("This certificate doesn't exist")

    return certificate_path
