import sqlite3
from hashlib import sha256

import pytest

from db.database import find_file_by_hash, init_db


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    init_db()


@pytest.fixture
def saved_record(database):
    record = {
        "id": 42,
        "sha256": sha256(b"sample document").digest(),
        "full_name": "Test Author",
        "date_of_birth": "2000-01-01",
        "registered_at": 1793106000,
        "reveal_fullname": 0,
    }
    connection = sqlite3.connect("database.sqlite3")
    try:
        connection.execute(
            "INSERT INTO files (id, sha256, full_name, date_of_birth, "
            "registered_at, reveal_fullname) VALUES (?, ?, ?, ?, ?, ?)",
            tuple(record.values()),
        )
        connection.commit()
    finally:
        connection.close()
    return record


def test_find_file_by_hash_returns_named_fields(saved_record):
    result = find_file_by_hash(saved_record["sha256"])

    assert isinstance(result, dict)
    assert result == saved_record
    assert isinstance(result["registered_at"], int)


def test_missing_hash_does_not_create_record(saved_record):
    assert find_file_by_hash(sha256(b"missing document").digest()) is None

    connection = sqlite3.connect("database.sqlite3")
    try:
        assert connection.execute("SELECT count(*) FROM files").fetchone() == (
            1,
        )
    finally:
        connection.close()


def test_init_db_preserves_records_and_uses_integer_time(saved_record):
    init_db()

    assert find_file_by_hash(saved_record["sha256"]) == saved_record
    connection = sqlite3.connect("database.sqlite3")
    try:
        column_types = {
            row[1]: row[2]
            for row in connection.execute("PRAGMA table_info(files)")
        }
        assert column_types["registered_at"] == "INTEGER"
    finally:
        connection.close()


def test_duplicate_hash_is_rejected(saved_record):
    connection = sqlite3.connect("database.sqlite3")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO files (sha256, full_name, date_of_birth, "
                "registered_at) VALUES (?, ?, ?, ?)",
                (
                    saved_record["sha256"],
                    "Another Author",
                    "2001-01-01",
                    1793106001,
                ),
            )
    finally:
        connection.close()
