import os
import tempfile
from pathlib import Path

import flask
from flask import jsonify, request, send_file
from werkzeug.utils import secure_filename

from backend.api import api_bp
from backend.checkers import register_filename_check
from db.database import add_and_check_in_db
from docgen.creator import create_certificate


@api_bp.post("/register")
def register() -> flask.Response:
    """Регистрация нового файла

    Выполняется попытка создании справки для нового файла. Для этого из
    запроса извлекаются: имя пользователя и его дата рождения - идентификаторы
    данного пользователя, файл, который требуется подписать, и флаг, желает ли
    пользователь показывать эти данные всем обладателям такого же файла в
    будущем. В случае возникновения ошибки на любом этапе процедуры подписи,
    возвращается ответ с сообщением об этой ошибке. В случае успешного процесса
    подписи возвращается её идентификатор и статус код о том, что всё было
    выполнено успешно.

    :return: Объект в формате:
    {
        "status": "success|failed",
        "message": "Error message if needed",
        "certificate_id": "uuid_of_certificate"
    }
    :rtype: flask.Responce
    """

    # Get all fields from frontend form
    name = request.form.get("name")
    surname = request.form.get("surname")
    patronymic = request.form.get("patronymic")

    date_of_birth = request.form.get("dob")

    uploaded_file = request.files["file"]
    filename = secure_filename(uploaded_file.filename)

    reveal_fullname_check = request.form.get("revealFullname") == "yes"

    # Uploading file check
    filename_status = register_filename_check(filename)

    if filename_status["status"] != "ok":
        return jsonify(
            {
                "status": "failed",
                "message": filename_status["message"],
                "certificate_id": None,
            }
        )

    # Working with file
    with tempfile.NamedTemporaryFile(
        mode="w+b", suffix=os.path.splitext(filename)[1]
    ) as temp_file:
        uploaded_file.save(temp_file.name)

        result = add_and_check_in_db(
            f"{surname} {name} {patronymic}".strip(),
            date_of_birth,
            Path(temp_file.name),
            reveal_fullname=reveal_fullname_check,
        )

    if result["status"] != "ok":
        return jsonify(
            {
                "status": "failed",
                "message": result["message"],
                "certificate_id": None,
            }
        )

    # Certificate generating
    uuid = create_certificate(result["id"], not reveal_fullname_check)

    return jsonify(
        {"status": "success", "message": "", "certificate_id": uuid}
    )


@api_bp.get("/certificate/<uuid>/pdf")
def get_certificate_pdf_by_uuid(uuid: str) -> flask.Response:
    """Выдача pdf-файла справки

    Выдаётся pdf-файл справки c соответствующим uuid.

    :param uuid: Идентификатор справки
    :type uuid: str
    :return: Файл в формате pdf
    :rtype: flask.Response
    """

    path_to_certificate = _cert_find_func(uuid)

    return send_file(
        path_to_certificate,
        as_attachment=True,
        download_name=f"Certificate for {uuid}.pdf",
    )


def _cert_find_func(uuid: str) -> Path: ...


@api_bp.get("/certificate/<uuid>/signature")
def get_certificate_signature_by_uuid(uuid: str) -> flask.Response:
    """Выдача файла подписи

    Выдаётся файл подписи справки с соответствующим uuid.

    :param uuid: Идентификатор справки
    :type uuid: str
    :return: Файл в формате p7s
    :rtype: flask.Response
    """

    path_to_sign = _sign_gen_func(uuid)

    return send_file(
        path_to_sign, as_attachment=True, download_name=f"Sign for {uuid}.p7s"
    )


def _sign_gen_func(uuid: str) -> Path: ...


@api_bp.post("/verify")
def verify_files_with_upload() -> flask.Response:
    """Проверка справки по подписи

    Пользователь отправляет файл справки в формате pdf и файл подписи
    в формате p7s. Файлы проверяются на корректность подписи. В случае
    успешной проверки - возвращается информация о подписи, в случае
    не пройленной проверки - сообщение об ошибке.

    :return: Объект в формате:
    {
        "status": "success",
        "message": "Error message if needed",
        "result": {
            "subject": "CN=...",
            "issuer": "CN=...",
            "serial_number": "serial_num_of_cert",
            "fingerprint": "fingerprint_of_cert",
            "issued": "yyyy-mm-dd",
            "expires": "yyyy-mm-dd",
        },
    }
    :rtype: flask.Response
    """

    cert_pdf = request.files["cert_pdf"]
    cert_pdf_name = secure_filename(cert_pdf.filename)
    cert_sign = request.files["cert_sign"]
    cert_sign_name = secure_filename(cert_sign.filename)

    with tempfile.TemporaryDirectory(prefix="exist_files_check_") as tmp_dir:
        cert_pdf.save(Path(tmp_dir) / cert_pdf_name)
        cert_sign.save(Path(tmp_dir) / cert_sign_name)

        responce = _verify_function(
            pdf_file=Path(tmp_dir) / cert_pdf_name,
            sign_file=Path(tmp_dir) / cert_sign_name,
        )

    if responce["status"] == "success":
        return jsonify(responce)
    return jsonify(responce)


def _verify_function(pdf_file: Path, sign_file: Path) -> dict: ...


@api_bp.get("/certificate/<uuid>")
def find_certificate(uuid: str) -> flask.Response:
    return jsonify(_find_request_to_db_handler(uuid))


def _find_request_to_db_handler(uuid: str) -> dict:
    """Обработка поиска файла по uuid в БД

    У модуля БД запрашивается справка по UUID. Если справка существует,
    то возвращается вся информация о владельце файла, если справки не
    существует, возвращается ошибка.

    :param uuid: UUID справки
    :type uuid: str
    :return: Отформатированный ответ модуля БД
    :rtype: dict
    """
    responce = _get_certificate_by_uuid(uuid)

    if responce["status"] == "ok":
        return {
            "status": "success",
            "result": {
                "timestamp": responce["timestamp"],
                "uuid": uuid,
                "file": responce["file"],
            },
        }
    else:
        return {"status": "failed", "message": responce["error"]}


def _get_certificate_by_uuid(uuid: str) -> dict: ...
