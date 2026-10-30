from pathlib import Path

from asn1crypto import cms
from pytest import fixture, raises

from crypto.generate_certificate import generate_certificates
from crypto.loading_certificate import get_latest_signing_certificate_info
from crypto.signing import get_report_signature
from crypto.verification import verify_signature
from db.hashing import calculate_hash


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


def test_normal_verification():
    other_file = Path("wrong_report.pdf")
    other_file.write_bytes(b"234")

    other_signature = Path("wrong_signature.p7s")
    other_signature.write_bytes(b"234")

    file_path, signature_path, cert_info = create_signed_report()

    assert verify_signature(file_path, signature_path) == (
        True,
        "Верификация успешна",
        cert_info,
    )
    assert verify_signature(other_file, signature_path) == (
        False,
        "Хэш файла не совпадает с хэшом в подписи",
        None,
    )
    assert verify_signature(file_path, other_signature) == (
        False,
        "Некорректная подпись",
        None,
    )
    assert verify_signature(other_signature, other_file) == (
        False,
        "Некорректная подпись",
        None,
    )


def test_verification_raises():
    file_path, signature_path, _ = create_signed_report()

    with raises(TypeError):
        verify_signature("123", signature_path)

    with raises(TypeError):
        verify_signature(file_path, "213")

    not_real_file = Path("123")

    with raises(FileNotFoundError):
        verify_signature(file_path, not_real_file)

    with raises(FileNotFoundError):
        verify_signature(not_real_file, signature_path)


def test_wrong_ca_verification():
    file_path, signature_path, _ = create_signed_report()

    ca_path = Path("data/certs/ca/ca.crt")
    ca_path.unlink()

    generate_certificates("Test Organisation", "Test CN")

    assert verify_signature(file_path, signature_path) == (
        False,
        "Подпись выдана некорректным сертификатом",
        None,
    )


def test_wrong_hash_in_signature():
    file_path, signature_path, _ = create_signed_report()

    wrong_file = Path("wrong.pdf")
    wrong_file.write_bytes(b"345")
    wrong_hash = calculate_hash(wrong_file)

    container = cms.ContentInfo.load(signature_path.read_bytes())
    signer = container["content"]["signer_infos"][0]

    for attr in signer["signed_attrs"]:
        if attr["type"].native == "message_digest":
            attr["values"][0] = wrong_hash
            break

    wrong_signature = Path("modified.p7s")
    wrong_signature.write_bytes(container.dump())

    assert verify_signature(file_path, wrong_signature) == (
        False,
        "Хэш файла не совпадает с хэшом в подписи",
        None,
    )
    assert verify_signature(wrong_file, wrong_signature) == (
        False,
        "Некорректная подпись",
        None,
    )


def test_changed_signature():
    report_path, signature_path, _ = create_signed_report()

    container = cms.ContentInfo.load(signature_path.read_bytes())
    signer = container["content"]["signer_infos"][0]
    original = signer["signature"].native

    signer["signature"] = bytes([(original[0] + 3) % 256]) + original[1:]
    signature_path.write_bytes(container.dump())

    assert verify_signature(report_path, signature_path) == (
        False,
        "Некорректная подпись",
        None,
    )


def test_old_signature_after_new_cert():
    report_path, signature_path, old_info = create_signed_report()

    generate_certificates("Test Organization", "Test CN")
    new_info = get_latest_signing_certificate_info()

    assert new_info["fingerprint"] != old_info["fingerprint"]
    assert verify_signature(report_path, signature_path) == (
        True,
        "Верификация успешна",
        old_info,
    )
