import sqlite3
from typing import TypedDict


class FileRecord(TypedDict):
    id: int
    sha256: bytes
    full_name: str
    date_of_birth: str
    registered_at: int
    reveal_fullname: int


def init_db():
    connection = sqlite3.connect("database.sqlite3")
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
    connection = sqlite3.connect("database.sqlite3")
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM files WHERE sha256 = ?", (file_hash,))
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
    connection = sqlite3.connect("database.sqlite3")
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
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
