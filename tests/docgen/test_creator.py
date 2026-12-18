from hashlib import sha256
from uuid import UUID

import pytest
from reportlab.platypus import Paragraph, SimpleDocTemplate

import doctimeproof.db as db
from config import config
from doctimeproof.crypto.generate_certificate import generate_certificates
from doctimeproof.crypto.verification import verify_signature
from doctimeproof.db import database
from doctimeproof.docgen import temp_storage
from doctimeproof.docgen.creator import create_certificate


@pytest.fixture
def storage(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    db_path = data_dir / "test.sqlite3"
    output_dir = tmp_path / "documents"
    monkeypatch.setattr(config.general, "data_folder", data_dir)
    monkeypatch.setattr(db, "DATA_FOLDER", data_dir)
    monkeypatch.setattr(db, "DB_PATH", db_path)
    monkeypatch.setattr(database, "DB_PATH", db_path)
    monkeypatch.setattr(temp_storage, "BASE_STORAGE_DIR", output_dir)
    db.init_db()
    return output_dir


@pytest.mark.parametrize(
    ("is_anonymous", "reveal_fullname", "shows_author"),
    [
        (False, False, True),
        (False, True, True),
        (True, False, False),
        (True, True, True),
    ],
)
def test_create_certificate(
    tmp_path, storage, monkeypatch, is_anonymous, reveal_fullname, shows_author
):
    source = tmp_path / "source.txt"
    source.write_bytes(b"registered document")
    author = "Иван Иванов"
    file_id = database.add_and_check_in_db(
        author, "2000-01-02", source, reveal_fullname
    )
    generate_certificates()

    paragraphs = []
    build_pdf = SimpleDocTemplate.build

    def capture_paragraphs(document, story):
        paragraphs.extend(
            item.getPlainText()
            for item in story
            if isinstance(item, Paragraph)
        )
        return build_pdf(document, story)

    monkeypatch.setattr(SimpleDocTemplate, "build", capture_paragraphs)

    certificate_uuid = create_certificate(file_id, is_anonymous)

    assert str(UUID(certificate_uuid)) == certificate_uuid
    certificate = database.get_certificate(certificate_uuid)
    assert certificate["id"] == file_id
    assert certificate["is_anonymous"] == int(is_anonymous)

    pdf_path = storage / f"{certificate_uuid}.pdf"
    signature_path = storage / f"{certificate_uuid}.pdf.p7s"
    assert pdf_path.read_bytes().startswith(b"%PDF-")
    verified, message, _ = verify_signature(pdf_path, signature_path)
    assert verified, message

    text = "\n".join(paragraphs)
    assert config.general.organization_name in text
    assert certificate_uuid in text
    assert sha256(source.read_bytes()).hexdigest() in text
    assert (author in text) is shows_author
    assert ("02.01.2000" in text) is shows_author


def test_create_certificate_rejects_missing_file(storage):
    with pytest.raises(KeyError):
        create_certificate(999)

    assert not storage.exists()
