from datetime import datetime
from pathlib import Path
from uuid import UUID

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from config import config
from doctimeproof.crypto.getting_cert_info import (
    CertificateInfo,
    get_latest_signing_certificate_info,
)
from doctimeproof.crypto.signing import get_report_signature
from doctimeproof.db.database import get_file_by_id, get_uuid

from .temp_storage import _get_named_storage_file

base = ParagraphStyle(
    "base",
    fontName="default-certificate-font",
    fontSize=12,
    leading=17,
    spaceAfter=8,
)

center = ParagraphStyle("center", parent=base, alignment=TA_CENTER)
right = ParagraphStyle("right", parent=base, alignment=TA_RIGHT)

title = ParagraphStyle(
    "title",
    fontName="default-certificate-font-bold",
    parent=base,
    fontSize=16,
    alignment=TA_CENTER,
    spaceAfter=16,
)

esig_text = ParagraphStyle(
    "esig_text",
    fontName="default-certificate-font",
    parent=base,
    fontSize=10,
    leading=12,
    spaceAfter=0,
    textColor=colors.HexColor("#007BFF"),
)

esig_title = ParagraphStyle(
    "esig_title",
    fontName="default-certificate-font-bold",
    parent=esig_text,
    alignment=TA_CENTER,
    spaceAfter=4,
)


def create_certificate(file_id: int, is_anonymous: bool = False) -> str:
    """Создаёт новую справку, получает UUID для неё, сохраняет PDF и подпись.

    :param is_anonymous: True, если справка должна быть анонимной
    :type is_anonymous: bool
    :param file_id: ID записи о файле в БД
    :type file_id: int
    :return: UUID справки
    :rtype: str
    :raises KeyError: Если запись о файле не найдена в БД по ID
    """
    file = get_file_by_id(file_id)
    if file is None:
        raise KeyError("Запись о файле с указанным ID в БД не найдена.")
    issued = datetime.now().astimezone()
    cert_uuid = get_uuid(file_id, int(issued.timestamp()), is_anonymous)
    reveal_name = not is_anonymous or file["reveal_fullname"] == 1
    register_timestamp = datetime.fromtimestamp(file["registered_at"])
    date_of_birth = datetime.strptime(file["date_of_birth"], "%Y-%m-%d")
    esig_cert_info = get_latest_signing_certificate_info()
    cert_path = _generate_certificate(
        str(cert_uuid),
        file["sha256"],
        register_timestamp,
        file["full_name"] if reveal_name else None,
        date_of_birth if reveal_name else None,
        esig_cert_info,
        issued,
    )
    get_report_signature(cert_path, esig_cert_info)
    return cert_uuid


def _generate_certificate(
    uuid: UUID,
    hash: bytes,
    register_timestamp: datetime,
    full_name: str | None = None,
    date_of_birth: datetime | None = None,
    certificate_info: CertificateInfo | None = None,
    issued: datetime | None = None,
) -> Path:
    """Генерирует PDF справки о регистрации файла.

    :param uuid: UUID справки
    :type uuid: str
    :param hash: Хеш файла, о котором выдается справка
    :type hash: bytes
    :param register_timestamp: Дата и время регистрации файла
    :type register_timestamp: datetime
    :param full_name: Полные ФИО автора файла (None для анонимной)
    :type full_name: str | None, optional
    :param date_of_birth: Дата рождения автора файла (None для
        анонимной)
    :type date_of_birth: datetime | None, optional
    :param issued: Дата выдачи справки (по умолчанию текущее время)
    :type issued: datetime | None, optional
    :return: Путь до созданного PDF-файла
    :rtype: Path
    """
    filepath = _get_named_storage_file(str(uuid) + ".pdf")
    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=A4,
        leftMargin=30 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="Справка о регистрации файла",
    )

    if issued is None:
        issued = datetime.now().astimezone()

    register_timestamp = register_timestamp.astimezone()
    timestamp_str = register_timestamp.strftime("%d.%m.%Y в %H:%M (%Z)")

    story = [
        Paragraph(
            f"<b>{config.general.organization_name}</b><br/>"
            + "Сервис подтверждения авторства документов",
            center,
        ),
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.black,
            spaceAfter=10,
            spaceBefore=10,
        ),
        Paragraph("СПРАВКА<br/>о регистрации файла", title),
        Paragraph(issued.strftime("%d.%m.%Y"), right),
        Paragraph(f"UUID: {uuid}", right),
        Paragraph(
            "Выдана в том, что по состоянию на "
            + f"<b>{issued.strftime('%H:%M (%Z) %d.%m.%Y')}</b>"
            + " в базе данных Сервиса содержится запись о загрузке"
            + f" <b>{timestamp_str}</b> файла,"
            + f" имеющего хеш (SHA-256) <b>{hash.hex()}</b>.",
            base,
        ),
    ]

    if full_name and date_of_birth:
        dob_str = date_of_birth.strftime("%d.%m.%Y")
        story.append(
            Paragraph(
                "Автор, указанный при загрузке"
                + f" файла: <b>{full_name}</b>"
                + f" (дата рождения: <b>{dob_str}</b>).",
                base,
            )
        )

    if certificate_info is not None:
        story.append(_return_esig_label(certificate_info))

    doc.build(story)
    return filepath


def _return_esig_label(certificate_info: CertificateInfo) -> Table:
    """Генерирует плашку об ЭП по данным сертификата.

    :param certificate_info: Данные сертификата ЭП
    :type certificate_info: CertificateInfo
    :return: Плашка об ЭП
    :rtype: Table
    """
    esig_title_text = "ДОКУМЕНТ ПОДПИСАН ЭЛЕКТРОННОЙ ПОДПИСЬЮ"
    iss_str = certificate_info["issue_date"].strftime("%d.%m.%Y")
    exp_str = certificate_info["expiration_date"].strftime("%d.%m.%Y")
    serial = certificate_info["serial_number"]
    common_name = certificate_info["subject"]
    table = Table(
        [
            [Paragraph(esig_title_text, esig_title)],
            [
                Paragraph(
                    f"Владелец: {common_name}<br/>"
                    + f"Сертификат: {serial}<br/>"
                    + f"Действителен с {iss_str} до {exp_str}",
                    esig_text,
                )
            ],
        ],
        colWidths=[300],
        hAlign=TA_RIGHT,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FCFF")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#007BFF")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ]
        )
    )
    return table
