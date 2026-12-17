from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from config import config

PDF_REGULAR_FONT = config.fonts.base_dir / config.fonts.regular_font
PDF_BOLD_FONT = config.fonts.base_dir / config.fonts.bold_font


def _register_fonts() -> None:
    """Регистрирует шрифты для использования в генераторе PDF.

    :raises FileNotFoundError: Выдаёт ошибку, если файл шрифта не найден
    """
    if "default-certificate-font" in pdfmetrics.getRegisteredFontNames():
        return
    for path in (PDF_REGULAR_FONT, PDF_BOLD_FONT):
        if not path.is_file():
            raise FileNotFoundError(f"Не найден шрифт {path}")
    pdfmetrics.registerFont(
        TTFont("default-certificate-font", PDF_REGULAR_FONT)
    )
    pdfmetrics.registerFont(
        TTFont("default-certificate-font-bold", PDF_BOLD_FONT)
    )
    pdfmetrics.registerFontFamily(
        "default-certificate-font",
        normal="default-certificate-font",
        bold="default-certificate-font-bold",
    )
