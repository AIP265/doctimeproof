import os
import tempfile
from pathlib import Path

import flask
from flask import jsonify, request, send_file
from werkzeug.utils import secure_filename

from backend.api import api_bp
from backend.checkers import register_filename_check
from crypto.verification import verify_signature
from db.database import add_and_check_in_db, find_file_by_hash, get_certificate
from db.hashing import calculate_hash
from docgen.creator import create_certificate
from docgen.temp_storage import get_base_storage_dir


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

        .. code-block:: json

            {
                "status": "success|failed",
                "message": "Error message if needed",
                "certificate_id": "uuid_of_certificate"
            }
    :rtype: flask.Responce
    """

    name = request.form.get("name")
    surname = request.form.get("surname")
    patronymic = request.form.get("patronymic")

    date_of_birth = request.form.get("dob")

    uploaded_file = request.files["file"]
    filename = secure_filename(uploaded_file.filename)

    reveal_fullname_check = request.form.get("revealFullname") == "yes"

    try:
        register_filename_check(filename)
    except TypeError as te:
        return jsonify(
            {
                "status": "failed",
                "message": str(te.args[0]),
                "certificate_id": None,
            }
        )

    with tempfile.NamedTemporaryFile(
        mode="w+b", suffix=os.path.splitext(filename)[1]
    ) as temp_file:
        uploaded_file.save(temp_file.name)

        try:
            id = add_and_check_in_db(
                f"{surname} {name} {patronymic}".strip(),
                date_of_birth,
                Path(temp_file.name),
                reveal_fullname=reveal_fullname_check,
            )
        except ValueError as va:
            return jsonify(
                {
                    "status": "failed",
                    "message": str(va.args[0]),
                    "certificate_id": None,
                }
            )

    try:
        uuid = create_certificate(id, False)
    except KeyError as ke:
        return jsonify(
            {
                "status": "failed",
                "message": str(ke.args[0]),
                "certificate_id": None,
            }
        )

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

    pdf_file = get_base_storage_dir() / Path(uuid + ".pdf")

    if pdf_file.exists():
        return send_file(
            pdf_file,
            as_attachment=True,
            download_name=f"Certificate for {uuid}.pdf",
        )
    else:
        return flask.Response(status=404)


@api_bp.get("/certificate/<uuid>/signature")
def get_certificate_signature_by_uuid(uuid: str) -> flask.Response:
    """Выдача файла подписи

    Выдаётся файл подписи справки с соответствующим uuid.

    :param uuid: Идентификатор справки
    :type uuid: str
    :return: Файл в формате p7s
    :rtype: flask.Response
    """

    sign_file = get_base_storage_dir() / Path(uuid + ".pdf.p7s")

    if sign_file.exists():
        return send_file(
            sign_file,
            as_attachment=True,
            download_name=f"Sign for {uuid}.pdf.p7s",
        )
    else:
        return flask.Response(status=404)


@api_bp.post("/verify")
def verify_files_with_upload() -> flask.Response:
    """Проверка справки по подписи

    Пользователь отправляет файл справки в формате pdf и файл подписи
    в формате p7s. Файлы проверяются на корректность подписи. В случае
    успешной проверки - возвращается информация о подписи, в случае
    не пройленной проверки - сообщение об ошибке.

    :return: Объект в формате:

        .. code-block:: json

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

    cert_pdf = request.files["pdf"]
    cert_pdf_name = secure_filename(cert_pdf.filename)
    cert_sign = request.files["esig"]
    cert_sign_name = secure_filename(cert_sign.filename)

    if len(cert_pdf_name) < 4 or cert_pdf_name[-4:] != ".pdf":
        return jsonify(
            {
                "status": "failed",
                "message": "Файл справки должен быть в формате .pdf",
                "result": None,
            }
        )
    if len(cert_sign_name) < 4 or cert_sign_name[-4:] != ".p7s":
        return jsonify(
            {
                "status": "failed",
                "message": "Файл подписи должен быть в формате .p7s",
                "result": None,
            }
        )

    with tempfile.TemporaryDirectory(prefix="exist_files_check_") as tmp_dir:
        cert_pdf_full_path = Path(tmp_dir) / cert_pdf_name
        cert_sign_full_path = Path(tmp_dir) / cert_sign_name

        cert_pdf.save(cert_pdf_full_path)
        cert_sign.save(cert_sign_full_path)

        try:
            responce = verify_signature(
                report_path=cert_pdf_full_path,
                signature_path=cert_sign_full_path,
            )
        except (TypeError, FileNotFoundError, OSError) as err:
            print(err.args[0])
            return flask.Response(status=500)

    if not responce[0]:
        return jsonify(
            {"status": "failed", "message": responce[1], "result": None}
        )

    cert_info = responce[2]

    return jsonify(
        {
            "status": "success",
            "message": "",
            "result": {
                "subject": cert_info["subject"],
                "issuer": cert_info["issuer"],
                "serial_number": str(cert_info["serial_number"]),
                "fingerprint": cert_info["fingerprint"],
                "issued": int(cert_info["issue_date"].timestamp()),
                "expires": int(cert_info["expiration_date"].timestamp()),
            },
        }
    )


@api_bp.post("/check")
def check_file_for_existence() -> flask.Response:
    """Проверка загруженного файла на уникальность

    Пользователь загружает файл и получает ответ: был ли файл, который он
    загрузил, загружен ранее. Если был, то кем и когда.

    :return: Объект формата:

        .. code-block:: json

            {
                "status": "Статус успешности выполнения проверки",
                "unique": "Флаг, уникален ли проверяемый файл",
                "hash": "Хэш файла",
                "result": {
                    "id": "Идентификатор файла",
                    "uploaded": "Дата загрузки",
                    "author": "ФИО автора файла",
                    "dob": "Дата рождения автора файла"
                }
            }
    :rtype: flask.Response
    """

    file = request.files["file"]
    filename = secure_filename(file.filename)

    with tempfile.NamedTemporaryFile(
        mode="w+b", suffix=os.path.splitext(filename)[1]
    ) as temp_file:
        file.save(temp_file.name)

        hash = calculate_hash(Path(temp_file.name))
        find_resp = find_file_by_hash(hash)

        if find_resp is None:
            return jsonify(
                {
                    "status": "success",
                    "unique": True,
                    "hash": hash.hex(),
                    "result": None,
                }
            )

        result = {
            "id": find_resp["id"],
            "uploaded": find_resp["registered_at"],
            "author": find_resp["full_name"],
            "dob": find_resp["date_of_birth"],
        }

        if find_resp["reveal_fullname"] == 0:
            result["author"] = ""
            result["dob"] = ""

        return jsonify(
            {
                "status": "success",
                "unique": False,
                "hash": hash.hex(),
                "result": result,
            }
        )


@api_bp.get("/certificate/<uuid>")
def verify_sign_by_uuid(uuid: str) -> flask.Response:
    """Получение информации о справке по UUID

    Пользователь вводит UUID справки и получает информацию о том, существует
    ли справка с таким UUID, если существует, то возвращаются все её поля.
    Если справка анонимная, то пользователю не возвращаются ФИО автора и его
    дата рождения. Если при загрузке файла автор указал, что его данные не
    нужно раскрывать, то его ФИО и дата рождения скрываются.

    :param uuid: Идентификатор справки
    :type uuid: str
    :return: Объект формата:

        .. code-block:: json

            {
                "status": "Статус успешности получения информации",
                "message": "Сообщение об ошибке при наличии",
                "result": {
                    "uuid": "UUID справки",
                    "timestamp": "Дата формирования справки",
                    "file": {
                        "author": "Автор файла, к которому выдана справка",
                        "dob": "Дата рождения автора",
                        "timestamp": "Дата загрузки файла",
                        "hash": "Хэш файла",
                    },
                },
            }
    :rtype: flask.Response
    """

    try:
        result_from_db = get_certificate(uuid=uuid)
    except KeyError as ke:
        return jsonify(
            {"status": "failed", "message": str(ke.args[0]), "result": None}
        )

    if result_from_db["is_anonymous"] == 1:
        result_from_db["date_of_birth"] = None
        result_from_db["full_name"] = None
    else:
        if result_from_db["reveal_fullname"] == 0:
            fullname = result_from_db["full_name"].split()
            fullname[0] = fullname[0][0] + "***" + fullname[0][-1]
            fullname = " ".join(fullname)

            result_from_db["full_name"] = fullname

    return jsonify(
        {
            "status": "success",
            "message": "",
            "result": {
                "uuid": result_from_db["uuid"],
                "timestamp": result_from_db["issued_at"],
                "file": {
                    "author": result_from_db["full_name"],
                    "dob": result_from_db["date_of_birth"],
                    "timestamp": result_from_db["registered_at"],
                    "hash": result_from_db["sha256"].hex(),
                },
            },
        }
    )
