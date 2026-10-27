import sqlite3


def init_db() -> None:
    connection = sqlite3.connect("database.sqlite3")
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                sha256 BLOB NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                registered_at TEXT NOT NULL,
                reveal_fullname INTEGER NOT NULL DEFAULT 0
            )
        """)
        connection.commit()
    finally:
        connection.close()


def find_file_by_hash(file_hash: bytes) -> tuple | None:
    """Возвращает строку таблицы files с указанным SHA-256 или None.

    :param file_hash: Хеш файла в виде 32 байтов.
    :return: Кортеж со всеми полями записи или None, если её нет.
    """
    connection = sqlite3.connect("database.sqlite3")
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM files WHERE sha256 = ?", (file_hash,))
        return cursor.fetchone()
    finally:
        connection.close()
