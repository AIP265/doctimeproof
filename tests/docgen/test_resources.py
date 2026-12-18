from unittest.mock import Mock

import pytest

from doctimeproof.docgen import fonts, temp_storage


def test_document_fonts_are_registered():
    regular = fonts.pdfmetrics.getFont("default-certificate-font")
    bold = fonts.pdfmetrics.getFont("default-certificate-font-bold")
    assert regular.face.name == b"DejaVuSans"
    assert bold.face.name == b"DejaVuSans-Bold"


@pytest.mark.parametrize("font_path", ["PDF_REGULAR_FONT", "PDF_BOLD_FONT"])
def test_register_fonts_rejects_missing_file(tmp_path, monkeypatch, font_path):
    missing_font = tmp_path / "missing.ttf"
    register_font = Mock()
    monkeypatch.setattr(fonts, font_path, missing_font)
    monkeypatch.setattr(fonts.pdfmetrics, "getRegisteredFontNames", list)
    monkeypatch.setattr(fonts.pdfmetrics, "registerFont", register_font)

    with pytest.raises(FileNotFoundError, match="missing[.]ttf"):
        fonts._register_fonts()

    register_font.assert_not_called()


def test_get_base_storage_dir_creates_directory(tmp_path, monkeypatch):
    storage_dir = tmp_path / "documents"
    monkeypatch.setattr(temp_storage, "BASE_STORAGE_DIR", storage_dir)

    assert temp_storage.get_base_storage_dir() == storage_dir
    assert storage_dir.is_dir()
    assert temp_storage.get_base_storage_dir() == storage_dir
