"""Хранение регистраций файлов и сведений о справках."""

import sqlite3

from config import config

DATA_FOLDER = config.general.data_folder
DB_PATH = DATA_FOLDER / "database.sqlite3"


def init_db():
    """Создание базы данных и таблиц в ней.

    :return: None.
    :rtype: None
    :raises OSError: Если невозможно создать папку хранения.
    :raises sqlite3.Error: Если невозможно открыть базу или выполнить
        запрос создания таблиц.
    """
    DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                sha256 BLOB NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                date_of_birth TEXT NOT NULL,
                registered_at INTEGER NOT NULL,
                reveal_fullname INTEGER NOT NULL DEFAULT 0
            );
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS certificates (
                id INTEGER NOT NULL REFERENCES files(id),
                uuid TEXT PRIMARY KEY NOT NULL,
                issued_at INTEGER NOT NULL,
                is_anonymous INTEGER NOT NULL
            )
            """
        )
        columns = connection.execute("PRAGMA table_info(certificates)")
        if "is_anonymous" not in {column[1] for column in columns}:
            # Для старых справок согласие на раскрытие данных неизвестно.
            connection.execute(
                "ALTER TABLE certificates ADD COLUMN "
                "is_anonymous INTEGER NOT NULL DEFAULT 1"
            )
        connection.commit()
    finally:
        connection.close()
