import os
import tempfile
from pathlib import Path

import flask
from flask import jsonify, request, send_file
from werkzeug.utils import secure_filename

from backend.api import api_bp


@api_bp.post("/register")
def register() -> flask.Responce:
    """Регистрация нового файла

    Выполняется попытка создании справки для нового файла. Для этого из
    запроса извлекаются: имя польователя и его дата рождения - идентификаторы
    данного пользователя и файл, который требуется подписать. В случае
    возникновения ошибки на любом этапе процедуры подписи, возвращается ответ
    с сообщением об этой ошибке. В случае успешного процесса подписи
    возвращается её идентификатор и статус код о том, что всё было выполнено
    успешно.

    :return: Объект, хранящий информацию о статусе запроса, сообщения
    об ошибках и идентификатор справки
    :rtype: Responce
    """

    name = request.form.get("name")
    date_of_birth = request.form.get("date_of_birth")

    uploaded_file = request.files["file"]
    filename = secure_filename(uploaded_file.filename)

    with tempfile.NamedTemporaryFile(
        mode="w+r", suffix=os.path.splitext(filename)[1]
    ) as temp_file:
        uploaded_file.save(temp_file.name)

        result = _some_func(name, date_of_birth, temp_file.name)

    # responce = {
    #     "status": "success|failed",
    #     "message": "Error message if needed",
    #     "certificate_id": "uuid_of_certificate"
    # }

    if result["status"] == "success":
        return jsonify(
            {
                "status": "success",
                "message": "",
                "certificate_id": result["certificate_id"],
            }
        )

    return jsonify(
        {
            "status": "failed",
            "message": result["message"],
            "certificate_id": "",
        }
    )


def _some_func(name: str, date_of_birth: str, path_to_file: str) -> dict:
    # функция - заглушка. по факту это
    # набор последовательно вызванных функций
    # Возвращает результат {
    #           "status": "success|failed",
    #           "message": "error message if needed",
    #           "certificate_id": "id"
    # }
    ...


@api_bp.get("/certificate/<uuid>/pdf")
def get_certificate_pdf_by_uuid(uuid):
    # Call certificate generator and give to it {uuid}
    # Receive path to file with certificate
    path_to_certificate = _cert_find_func(uuid)

    return send_file(
        path_to_certificate,
        as_attachment=True,
        download_name=f"Certificate for {uuid}.pdf",
    )


def _cert_find_func(uuid: str) -> Path: ...


@api_bp.get("/certificate/<uuid>/signature")
def get_certificate_signature_by_uuid(uuid):
    # Call sign generator and give to it {uuid}
    # Receive path to file with sign
    path_to_sign = _sign_gen_func(uuid)

    return send_file(
        path_to_sign, as_attachment=True, download_name=f"Sign for {uuid}.pdf"
    )


def _sign_gen_func(uuid: str) -> Path: ...


@api_bp.post("/verify")
def verify_files_with_upload():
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

    # Simplified statements without solid logic
    if responce["status"] == "success":
        return jsonify(
            {
                "status": "success",
                "message": "",
                "result": {
                    "subject": "CN=...",
                    "issuer": "CN=...",
                    "serial_number": "serial_num_of_cert",
                    "fingerprint": "fingerprint_of_cert",
                    "issued": "yyyy-mm-dd",
                    "expires": "yyyy-mm-dd",
                },
            }
        )
    return jsonify(
        {
            "status": "failed",
            "message": "Error message",
            "result": {
                "subject": "CN=None",
                "issuer": "CN=None",
                "serial_number": "None",
                "fingerprint": "None",
                "issued": "None",
                "expires": "None",
            },
        }
    )


def _verify_function(pdf_file: Path, sign_file: Path) -> dict: ...
