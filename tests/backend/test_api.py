import io
from datetime import datetime, timezone

import pytest

import doctimeproof.backend.api.routes as api_routes


def uploaded_file(filename="document.pdf", content=b"document"):
    return (io.BytesIO(content), filename)


def test_register_returns_certificate_id(client, monkeypatch):
    captured = {}

    def fake_add(full_name, date_of_birth, path, reveal_fullname):
        captured.update(
            full_name=full_name,
            date_of_birth=date_of_birth,
            path=path,
            reveal_fullname=reveal_fullname,
        )
        assert path.read_bytes() == b"document"
        return 17

    monkeypatch.setattr(api_routes, "add_and_check_in_db", fake_add)

    def create_certificate(file_id, anonymous):
        return "certificate-uuid"

    monkeypatch.setattr(api_routes, "create_certificate", create_certificate)

    response = client.post(
        "/api/v1/register",
        data={
            "name": "Ivan",
            "surname": "Petrov",
            "patronymic": "Sergeevich",
            "dob": "2000-01-02",
            "revealFullname": "yes",
            "file": uploaded_file(),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "success",
        "message": "",
        "certificate_id": "certificate-uuid",
    }
    assert captured["full_name"] == "Petrov Ivan Sergeevich"
    assert captured["date_of_birth"] == "2000-01-02"
    assert captured["reveal_fullname"] is True


def test_register_rejects_unsupported_file_before_database(
    client, monkeypatch
):
    monkeypatch.setattr(
        api_routes,
        "add_and_check_in_db",
        lambda *args, **kwargs: pytest.fail("database must not be called"),
    )

    response = client.post(
        "/api/v1/register",
        data={"file": uploaded_file("document.exe")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "failed",
        "message": (
            "File must have one of this extensions: "
            "('.txt', '.pdf', '.docx')"
        ),
        "certificate_id": None,
    }


def test_register_returns_duplicate_file_error(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "add_and_check_in_db",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            ValueError("Файл уже существует")
        ),
    )

    response = client.post(
        "/api/v1/register",
        data={"file": uploaded_file("document.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "failed",
        "message": "Файл уже существует",
        "certificate_id": None,
    }


@pytest.mark.parametrize(
    ("endpoint", "filename", "download_name"),
    [
        (
            "/api/v1/certificate/cert-1/pdf",
            "cert-1.pdf",
            "Certificate for cert-1.pdf",
        ),
        (
            "/api/v1/certificate/cert-1/signature",
            "cert-1.pdf.p7s",
            "Sign for cert-1.pdf.p7s",
        ),
    ],
)
def test_certificate_download_returns_existing_file(
    client, monkeypatch, tmp_path, endpoint, filename, download_name
):
    file_path = tmp_path / filename
    file_path.write_bytes(b"certificate data")
    monkeypatch.setattr(api_routes, "get_base_storage_dir", lambda: tmp_path)

    response = client.get(endpoint)

    assert response.status_code == 200
    assert response.data == b"certificate data"
    assert response.headers["Content-Disposition"] == (
        f'attachment; filename="{download_name}"'
    )


@pytest.mark.parametrize(
    "endpoint",
    [
        "/api/v1/certificate/missing/pdf",
        "/api/v1/certificate/missing/signature",
    ],
)
def test_certificate_download_returns_not_found_for_missing_file(
    client, monkeypatch, tmp_path, endpoint
):
    monkeypatch.setattr(api_routes, "get_base_storage_dir", lambda: tmp_path)

    assert client.get(endpoint).status_code == 404


def certificate_info():
    return {
        "subject": "Test Signer",
        "issuer": "Test CA",
        "serial_number": 123,
        "fingerprint": "ab" * 32,
        "issue_date": datetime(2024, 1, 1, tzinfo=timezone.utc),
        "expiration_date": datetime(2025, 1, 1, tzinfo=timezone.utc),
    }


def test_verify_files_with_upload_returns_signature_info(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "verify_signature",
        lambda report_path, signature_path: (
            True,
            "Верификация успешна",
            certificate_info(),
        ),
    )

    response = client.post(
        "/api/v1/verify",
        data={
            "pdf": uploaded_file("certificate.pdf"),
            "esig": uploaded_file("signature.p7s"),
        },
        content_type="multipart/form-data",
    )

    body = response.get_json()
    assert response.status_code == 200
    assert body["status"] == "success"
    assert body["message"] == ""
    assert body["result"] == {
        "subject": "Test Signer",
        "issuer": "Test CA",
        "serial_number": "123",
        "fingerprint": "ab" * 32,
        "issued": 1704067200,
        "expires": 1735689600,
    }


def test_verify_files_with_upload_returns_verification_failure(
    client, monkeypatch
):
    monkeypatch.setattr(
        api_routes,
        "verify_signature",
        lambda report_path, signature_path: (
            False,
            "Некорректная подпись",
            None,
        ),
    )

    response = client.post(
        "/api/v1/verify",
        data={
            "pdf": uploaded_file("certificate.pdf"),
            "esig": uploaded_file("signature.p7s"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "failed",
        "message": "Некорректная подпись",
        "result": None,
    }


@pytest.mark.parametrize(
    ("pdf_name", "signature_name", "message"),
    [
        (
            "certificate.txt",
            "signature.p7s",
            "Файл справки должен быть в формате .pdf",
        ),
        (
            "certificate.pdf",
            "signature.txt",
            "Файл подписи должен быть в формате .p7s",
        ),
    ],
)
def test_verify_files_with_upload_rejects_wrong_extensions(
    client, monkeypatch, pdf_name, signature_name, message
):
    monkeypatch.setattr(
        api_routes,
        "verify_signature",
        lambda *args, **kwargs: pytest.fail(
            "signature verification must not run"
        ),
    )

    response = client.post(
        "/api/v1/verify",
        data={
            "pdf": uploaded_file(pdf_name),
            "esig": uploaded_file(signature_name),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "failed",
        "message": message,
        "result": None,
    }


@pytest.mark.parametrize(
    "error",
    [
        TypeError("bad signature"),
        FileNotFoundError("missing"),
        OSError("read error"),
    ],
)
def test_verify_files_with_upload_returns_server_error_on_verifier_error(
    client, monkeypatch, error
):
    monkeypatch.setattr(
        api_routes,
        "verify_signature",
        lambda *args, **kwargs: (_ for _ in ()).throw(error),
    )

    response = client.post(
        "/api/v1/verify",
        data={
            "pdf": uploaded_file("certificate.pdf"),
            "esig": uploaded_file("signature.p7s"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 500


def test_check_file_returns_unique_result(client, monkeypatch):
    expected_hash = bytes.fromhex("12" * 32)
    monkeypatch.setattr(
        api_routes, "calculate_hash", lambda path: expected_hash
    )
    monkeypatch.setattr(
        api_routes, "find_file_by_hash", lambda file_hash: None
    )

    response = client.post(
        "/api/v1/check",
        data={"file": uploaded_file("document.txt", b"unique")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "success",
        "unique": True,
        "hash": "12" * 32,
        "result": None,
    }


def test_check_file_returns_public_existing_file_data(client, monkeypatch):
    expected_hash = bytes.fromhex("34" * 32)
    record = {
        "id": 9,
        "registered_at": 1700000000,
        "full_name": "Ivan Petrov",
        "date_of_birth": "2000-01-02",
        "reveal_fullname": 1,
    }
    monkeypatch.setattr(
        api_routes, "calculate_hash", lambda path: expected_hash
    )
    monkeypatch.setattr(
        api_routes, "find_file_by_hash", lambda file_hash: record
    )

    response = client.post(
        "/api/v1/check",
        data={"file": uploaded_file("document.txt")},
        content_type="multipart/form-data",
    )

    assert response.get_json() == {
        "status": "success",
        "unique": False,
        "hash": "34" * 32,
        "result": {
            "id": 9,
            "uploaded": 1700000000,
            "author": "Ivan Petrov",
            "dob": "2000-01-02",
        },
    }


def test_check_file_hides_private_existing_file_data(client, monkeypatch):
    expected_hash = bytes.fromhex("56" * 32)
    record = {
        "id": 10,
        "registered_at": 1700000001,
        "full_name": "Ivan Petrov",
        "date_of_birth": "2000-01-02",
        "reveal_fullname": 0,
    }
    monkeypatch.setattr(
        api_routes, "calculate_hash", lambda path: expected_hash
    )
    monkeypatch.setattr(
        api_routes, "find_file_by_hash", lambda file_hash: record
    )

    response = client.post(
        "/api/v1/check",
        data={"file": uploaded_file("document.txt")},
        content_type="multipart/form-data",
    )

    assert response.get_json()["result"]["author"] == ""
    assert response.get_json()["result"]["dob"] == ""


def test_verify_sign_by_uuid_returns_certificate_data(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "get_certificate",
        lambda uuid: {
            "uuid": uuid,
            "issued_at": 1700000010,
            "registered_at": 1700000000,
            "sha256": bytes.fromhex("78" * 32),
            "full_name": "Ivan Petrov",
            "date_of_birth": "2000-01-02",
            "reveal_fullname": 1,
            "is_anonymous": 0,
        },
    )

    response = client.get("/api/v1/certificate/cert-uuid")

    assert response.get_json() == {
        "status": "success",
        "message": "",
        "result": {
            "uuid": "cert-uuid",
            "timestamp": 1700000010,
            "file": {
                "author": "Ivan Petrov",
                "dob": "2000-01-02",
                "timestamp": 1700000000,
                "hash": "78" * 32,
            },
        },
    }


def test_verify_sign_by_uuid_masks_private_author_data(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "get_certificate",
        lambda uuid: {
            "uuid": uuid,
            "issued_at": 1700000010,
            "registered_at": 1700000000,
            "sha256": b"hash",
            "full_name": "Ivan Petrov",
            "date_of_birth": "2000-01-02",
            "reveal_fullname": 0,
            "is_anonymous": 0,
        },
    )

    response = client.get("/api/v1/certificate/cert-uuid")
    result = response.get_json()["result"]["file"]

    assert result["author"] == "I***n Petrov"
    assert result["dob"] == "2000-01-02"


def test_verify_sign_by_uuid_hides_anonymous_author_data(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "get_certificate",
        lambda uuid: {
            "uuid": uuid,
            "issued_at": 1700000010,
            "registered_at": 1700000000,
            "sha256": b"hash",
            "full_name": "Ivan Petrov",
            "date_of_birth": "2000-01-02",
            "reveal_fullname": 1,
            "is_anonymous": 1,
        },
    )

    result = client.get("/api/v1/certificate/cert-uuid").get_json()["result"][
        "file"
    ]

    assert result["author"] is None
    assert result["dob"] is None


def test_verify_sign_by_uuid_returns_not_found_error(client, monkeypatch):
    monkeypatch.setattr(
        api_routes,
        "get_certificate",
        lambda uuid: (_ for _ in ()).throw(KeyError("Справка не найдена")),
    )

    response = client.get("/api/v1/certificate/missing")

    assert response.status_code == 200
    assert response.get_json() == {
        "status": "failed",
        "message": "Справка не найдена",
        "result": None,
    }
