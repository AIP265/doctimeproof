import sqlite3
import time
from pathlib import Path
from typing import TypedDict

from .hashing import calculate_hash


class FileRecord(TypedDict):
    id: int
    sha256: bytes
    full_name: str
    date_of_birth: str
    registered_at: int
    reveal_fullname: int


def init_db():
    Path("data").mkdir(exist_ok=True)
    connection = sqlite3.connect("data/database.sqlite3")
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                sha256 BLOB NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                registered_at INTEGER NOT NULL,
                reveal_fullname INTEGER NOT NULL DEFAULT 0
            )
        """
        )
        connection.commit()
    finally:
        connection.close()


def find_file_by_hash(file_hash: bytes) -> FileRecord | None:
    connection = sqlite3.connect("data/database.sqlite3")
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


def get_file_by_id(file_id: int) -> FileRecord | None:
    connection = sqlite3.connect("data/database.sqlite3")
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
) -> int:
    connection = sqlite3.connect("data/database.sqlite3")
    try:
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
    finally:
        connection.close()


def add_and_check_in_db(
    full_name: str,
    date_of_birth: str,
    path_to_file: Path,
    reveal_fullname: bool,
) -> dict:
    hash = calculate_hash(path_to_file)
    connection = sqlite3.connect("data/database.sqlite3")
    cursor = connection.cursor()
    if cursor.execute(
        "SELECT sha256 FROM files WHERE sha256 = ?", (hash,)
    ).fetchone():
        raw = cursor.execute(
            "SELECT id FROM files WHERE sha256 = ?", (hash,)
        ).fetchone()
        connection.close()
        return {
            "status": "failed",
            "message": "Файл уже существует",
            "id": raw[0],
        }
    else:
        file_id = add_file(
            hash,
            full_name,
            date_of_birth,
            reveal_fullname,
        )
        connection.close()
        return {"status": "ok", "message": "Файл был добавлен", "id": file_id}
