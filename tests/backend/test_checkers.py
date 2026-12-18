import pytest

from doctimeproof.backend.checkers import register_filename_check


@pytest.mark.parametrize(
    "filename", ["document.txt", "document.pdf", "document.docx"]
)
def test_register_filename_check_accepts_supported_extension(filename):
    assert register_filename_check(filename) is None


@pytest.mark.parametrize(
    "filename", ["document", "document.exe", "document.pdf.txt"]
)
def test_register_filename_check_rejects_invalid_filename(filename):
    with pytest.raises(TypeError):
        register_filename_check(filename)


def test_register_filename_check_reports_multiple_extensions():
    with pytest.raises(TypeError, match="only one extension"):
        register_filename_check("archive.tar.pdf")


def test_register_filename_check_reports_unsupported_extension():
    with pytest.raises(TypeError, match="one of this extensions"):
        register_filename_check("document.png")
