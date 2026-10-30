from pathlib import Path

from asn1crypto import cms
from cryptography.hazmat.primitives import hashes
from pytest import fixture, raises

from crypto.generate_certificate import generate_certificates
from crypto.loading_certificate import (
    _find_latest_signing_certificate,
    _load_certificate,
    get_latest_signing_certificate_info,
)
from crypto.signing import get_report_signature


@fixture(autouse=True)
def isolated_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def create_signed_report():
    generate_certificates("Test Organization", "Test Signer")

    report = Path("report.pdf")
    report.write_bytes(b"Test_document")

    info = get_latest_signing_certificate_info()
    signature = get_report_signature(report, info)

    return report, signature, info


def test_signing():
    report, signature_path, _ = create_signed_report()

    try:
        assert signature_path.is_file()
        assert signature_path.suffix == ".p7s"
        assert signature_path.read_bytes()
        assert signature_path == report.with_name(report.name + ".p7s")
    finally:
        signature_path.unlink(missing_ok=True)


def test_signing_filenotfounderror():
    generate_certificates("Test Organization", "Test CN")
    info = get_latest_signing_certificate_info()
    info["fingerprint"] = "0" * 64

    report = Path("report.pdf")
    report.write_text("test document")

    with raises(FileNotFoundError):
        signature_path = get_report_signature(report, info)
        signature_path.unlink()


def test_signing_oserror():
    generate_certificates("Test Organization", "Test CN")
    info = get_latest_signing_certificate_info()

    report = Path("report.pdf")

    with raises(OSError):
        signature_path = get_report_signature(report, info)
        signature_path.unlink()


def test_signature_contains_certificate_hash():
    _, signature_path, _ = create_signed_report()

    certificate = _load_certificate(_find_latest_signing_certificate())

    container = cms.ContentInfo.load(signature_path.read_bytes())
    signer = container["content"]["signer_infos"][0]

    matches = []
    for attr in signer["signed_attrs"]:
        if attr["type"].native == "signing_certificate_v2":
            matches.append(attr)

    assert len(matches) == 1
    assert len(matches[0]["values"]) == 1

    cert_hash = matches[0]["values"][0]["certs"][0]

    assert cert_hash["hash_algorithm"]["algorithm"].native == "sha256"
    assert cert_hash["cert_hash"].native == certificate.fingerprint(
        hashes.SHA256()
    )
