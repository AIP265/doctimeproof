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


def get_uuid(cert_id: int, issued_at: int) -> str:
    # Пример вывода функции
    # {
    #     "id": 7,
    #     "sha256": b"...",  # хеш, 32 байта
    #     "full_name": "Иван Иванов",
    #     "date_of_birth": "2005-08-21",
    #     "registered_at": 1794000000,
    #     "reveal_fullname": 0,
    #     "uuid": "550e8400-e29b-41d4-a716-446655440000",
    #     "issued_at": 1794000100,
    # }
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
            issued_at
        )
        VALUES (?,?,?)
        """,
        (cert_id, generated_uuid, issued_at),
    )
    connection.commit()
    connection.close()
    return generated_uuid


def get_certificate(uuid: str) -> dict:
    # Пример вывода функции
    # {
    #     "id": 7,
    #     "sha256": b"...",
    #     "full_name": None,
    #     "date_of_birth": None,
    #     "registered_at": 1794000000,
    #     "reveal_fullname": 0,
    #     "status": "ok",
    #     "uuid": "550e8400-e29b-41d4-a716-446655440000",
    #     "issued_at": 1794000100,
    # }
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    cursor.execute(
        """
        SELECT id, uuid, issued_at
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
    if not file["reveal_fullname"]:
        file["full_name"] = None
        file["date_of_birth"] = None
    return file
