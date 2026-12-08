"""Добавление и поиск регистраций файлов и справок в SQLite.
"""

import sqlite3
import time
import uuid
from pathlib import Path
from typing import TypedDict

from . import DB_PATH
from .hashing import calculate_hash


class FileRecord(TypedDict):
    id: int
    sha256: bytes
    full_name: str
    date_of_birth: str
    registered_at: int
    reveal_fullname: int


def find_file_by_hash(file_hash: bytes) -> dict | None:
    """Находит регистрации файла по SHA-256

    :param file_hash: SHA-256 искомого файла в виде 32 байтов.
    :type file_hash: bytes
    :return: Словарь с полями id, sha256, full_name,
        date_of_birth, registered_at и reveal_fullname.
        Если запись отсутствует, возвращается None.
    :rtype: dict | None
    :raises sqlite3.Error: При ошибке обращения к базе данных.
    """

    connection = sqlite3.connect(DB_PATH)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT id, sha256, full_name, date_of_birth,
                   registered_at, reveal_fullname
            FROM files
            WHERE sha256 = ?
            """,
            (file_hash,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            "id": row[0],
            "sha256": row[1],
            "full_name": row[2],
            "date_of_birth": row[3],
            "registered_at": row[4],
            "reveal_fullname": row[5],
        }
    finally:
        connection.close()


def get_file_by_id(file_id: int) -> dict | None:
    """Находит регистрацию файла по её числовому ID.

    :param file_id: ID регистрации из таблицы files.
    :type file_id: int
    :return: Словарь с полями id, sha256, full_name,
        date_of_birth, registered_at и reveal_fullname.
        Если запись отсутствует, возвращается None.
    :rtype: dict | None
    :raises sqlite3.Error: При ошибке обращения к базе данных.
    """
    connection = sqlite3.connect(DB_PATH)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT id, sha256, full_name, date_of_birth,
                   registered_at, reveal_fullname
            FROM files
            WHERE id = ?
            """,
            (file_id,),
        )
        row = cursor.fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "sha256": row[1],
            "full_name": row[2],
            "date_of_birth": row[3],
            "registered_at": row[4],
            "reveal_fullname": row[5],
        }
    finally:
        connection.close()


def add_file(
    file_hash: bytes,
    full_name: str,
    date_of_birth: str,
    reveal_fullname: bool,
    connection: sqlite3.Connection,
) -> int:
    """Добавляет регистрацию в базу данных

    Время регистрации определяется по системным часам.
    ID новой записи создаётся SQLite автоматически.

    Функция выполняет commit переданного соединения.
    Закрытие соединения выполняет вызывающий код.

    :param file_hash: SHA-256 файла в виде 32 байтов.
    :type file_hash: bytes
    :param full_name: ФИО автора.
    :type full_name: str
    :param date_of_birth: Дата рождения в формате YYYY-MM-DD.
    :type date_of_birth: str
    :param reveal_fullname: Согласие автора на раскрытие данных.
    :type reveal_fullname: bool
    :param connection: Открытое соединение с базой данных.
    :type connection: sqlite3.Connection
    :return: ID добавленной регистрации.
    :rtype: int
    :raises sqlite3.IntegrityError: При повторном хеше
        или нарушении других ограничений таблицы.
    :raises sqlite3.Error: При других ошибках работы с БД.
    """
    cursor = connection.cursor()
    cursor.execute(
        """
        INSERT INTO files (
            sha256,
            full_name,
            date_of_birth,
            registered_at,
            reveal_fullname
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            file_hash,
            full_name,
            date_of_birth,
            int(time.time()),
            int(reveal_fullname),
        ),
    )
    file_id = cursor.lastrowid
    connection.commit()
    return file_id


def add_and_check_in_db(
    full_name: str,
    date_of_birth: str,
    path_to_file: Path,
    reveal_fullname: bool,
) -> int:
    """
    Регистрирует файл с предварительной проверкой дубликата.

    Вычисляет SHA-256 содержимого файла и ищет его в базе.
    Если совпадений нет, добавляет новую регистрацию.

    :param full_name: ФИО автора.
    :type full_name: str
    :param date_of_birth: Дата рождения в формате YYYY-MM-DD.
    :type date_of_birth: str
    :param path_to_file: Путь к регистрируемому файлу.
    :type path_to_file: Path
    :param reveal_fullname: Согласие автора на раскрытие данных.
    :type reveal_fullname: bool
    :return: ID новой регистрации файла.
    :rtype: int
    :raises ValueError: Если файл с таким хешем уже зарегистрирован.
    :raises OSError: При ошибке чтения файла.
    :raises sqlite3.Error: При ошибке обращения к базе данных.
    """

    hash = calculate_hash(path_to_file)
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    if cursor.execute(
        "SELECT sha256 FROM files WHERE sha256 = ?", (hash,)
    ).fetchone():
        connection.close()
        raise ValueError("Файл уже существует")
    else:
        file_id = add_file(
            hash,
            full_name,
            date_of_birth,
            reveal_fullname,
            connection,
        )
        connection.close()
        return file_id


def get_uuid(
    cert_id: int,
    issued_at: int,
    is_anonymous: bool,
) -> str:
    """Создаёт запись о справке и возвращает её UUID.

    :param cert_id: ID регистрации файла из таблицы files.
    :type cert_id: int
    :param issued_at: Unix-время выдачи справки в секундах.
    :type issued_at: int
    :param is_anonymous: True, если справка выдана анонимно.
    :type is_anonymous: bool
    :return: UUID созданной справки строкой.
    :rtype: str
    :raises KeyError: Если регистрация файла не найдена.
    :raises sqlite3.Error: При ошибке обращения к базе данных.
    """
    file = get_file_by_id(cert_id)
    if file is None:
        raise KeyError("Регистрация файла не найдена")
    connection = sqlite3.connect(DB_PATH)
    generated_uuid = str(uuid.uuid4())
    cursor = connection.cursor()
    connection.execute("PRAGMA foreign_keys = ON")
    cursor.execute(
        """
        INSERT INTO certificates (
            id,
            uuid,
            issued_at,
            is_anonymous
        )
        VALUES (?,?,?,?)
        """,
        (cert_id, generated_uuid, issued_at, int(is_anonymous)),
    )
    connection.commit()
    connection.close()
    return generated_uuid


def get_certificate(uuid: str) -> dict:
    """Возвращает сведения о справке и зарегистрированном файле по UUID

    :param uuid: UUID искомой справки.
    :type uuid: str
    :return: Словарь с полями id, sha256, full_name,
        date_of_birth, registered_at, reveal_fullname,
        uuid, issued_at и is_anonymous.
    :rtype: dict
    :raises KeyError: Если справка или связанная регистрация
        файла не найдена.
    :raises sqlite3.Error: При ошибке обращения к базе данных.
    """
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT id, uuid, issued_at, is_anonymous
        FROM certificates
        WHERE uuid = ?
        """,
        (uuid,),
    )
    row = cursor.fetchone()
    connection.close()
    if row is None:
        raise KeyError("Справка не найдена")
    file = get_file_by_id(row[0])
    if file is None:
        raise KeyError("Регистрация файла не найдена")
    file["uuid"] = row[1]
    file["issued_at"] = row[2]
    file["is_anonymous"] = row[3]
    return file
