import hashlib
import sqlite3
import time
from uuid import UUID, uuid4

import pytest

import doctimeproof.db as db
from doctimeproof.db import database


@pytest.fixture
def connection(tmp_path, monkeypatch):
    db_path = tmp_path / "test.sqlite3"
    monkeypatch.setattr(db, "DATA_FOLDER", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", db_path)
    monkeypatch.setattr(database, "DB_PATH", db_path)
    db.init_db()
    connection = sqlite3.connect(db_path)
    try:
        yield connection
    finally:
        connection.close()


@pytest.fixture
def saved_file(connection):
    record = {
        "id": 7,
        "sha256": hashlib.sha256(b"abc").digest(),
        "full_name": "Иван Иванов",
        "date_of_birth": "2005-08-21",
        "registered_at": 1794000000,
        "reveal_fullname": 0,
    }
    connection.execute(
        """
        INSERT INTO files (
            id, sha256, full_name, date_of_birth,
            registered_at, reveal_fullname
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            record["id"],
            record["sha256"],
            record["full_name"],
            record["date_of_birth"],
            record["registered_at"],
            record["reveal_fullname"],
        ),
    )
    connection.commit()
    return record


def test_get_file_by_id(saved_file):
    result = database.get_file_by_id(saved_file["id"])
    assert result == saved_file


def test_get_file_by_id_missing(connection):
    assert database.get_file_by_id(999) is None


def test_find_file_by_hash(saved_file):
    assert database.find_file_by_hash(saved_file["sha256"]) == saved_file


def test_find_file_by_hash_missing(connection):
    assert database.find_file_by_hash(b"\x02" * 32) is None


def test_add_file(connection):
    for reveal_fullname in (False, True):
        content = f"file with reveal_fullname={reveal_fullname}"
        file_hash = hashlib.sha256(content.encode()).digest()
        before = int(time.time())
        file_id = database.add_file(
            file_hash,
            "Анна O'Brien",
            "2001-01-01",
            reveal_fullname,
            connection,
        )
        after = int(time.time())
        reader = sqlite3.connect(database.DB_PATH)
        try:
            row = reader.execute(
                """
                SELECT id, sha256, full_name, date_of_birth,
                       registered_at, reveal_fullname
                FROM files WHERE id = ?
                """,
                (file_id,),
            ).fetchone()
        finally:
            reader.close()

        assert isinstance(file_id, int)
        assert row[0] == file_id
        assert row[1] == file_hash
        assert row[2] == "Анна O'Brien"
        assert row[3] == "2001-01-01"
        assert row[4] >= before
        assert row[4] <= after
        assert row[5] == int(reveal_fullname)
        assert connection.execute("SELECT 1").fetchone() == (1,)


def test_add_file_duplicate(connection, saved_file):
    with pytest.raises(sqlite3.IntegrityError):
        database.add_file(
            saved_file["sha256"],
            "Другой автор",
            "2000-01-01",
            True,
            connection,
        )
    assert database.get_file_by_id(saved_file["id"]) == saved_file


def test_add_and_check_in_db(connection, tmp_path):
    path = tmp_path / "example.txt"
    path.write_bytes(b"abc")

    file_id = database.add_and_check_in_db(
        "Иван Иванов",
        "2005-08-21",
        path,
        False,
    )
    row = connection.execute(
        """
        SELECT sha256, full_name, date_of_birth, reveal_fullname
        FROM files WHERE id = ?
        """,
        (file_id,),
    ).fetchone()

    assert isinstance(file_id, int)
    assert row == (
        hashlib.sha256(b"abc").digest(),
        "Иван Иванов",
        "2005-08-21",
        0,
    )


def test_add_and_check_duplicate(connection, saved_file, tmp_path):
    path = tmp_path / "different_name.txt"
    path.write_bytes(b"abc")

    with pytest.raises(ValueError, match="Файл уже существует"):
        database.add_and_check_in_db(
            "Другой автор",
            "2000-01-01",
            path,
            True,
        )

    assert connection.execute("SELECT count(*) FROM files").fetchone() == (1,)
    assert database.get_file_by_id(saved_file["id"]) == saved_file


def test_add_and_check_missing_file(connection, tmp_path):
    with pytest.raises(FileNotFoundError):
        database.add_and_check_in_db(
            "Иван Иванов",
            "2005-08-21",
            tmp_path / "missing.txt",
            False,
        )
    assert connection.execute("SELECT count(*) FROM files").fetchone() == (0,)


def test_get_uuid(connection, saved_file):
    for is_anonymous in (False, True):
        result = database.get_uuid(saved_file["id"], 1794000100, is_anonymous)
        row = connection.execute(
            "SELECT id, issued_at, is_anonymous "
            "FROM certificates WHERE uuid = ?",
            (result,),
        ).fetchone()

        assert isinstance(result, str)
        assert UUID(result).version == 4
        assert row == (saved_file["id"], 1794000100, int(is_anonymous))


def test_get_uuid_twice_for_same_file(connection, saved_file):
    first = database.get_uuid(saved_file["id"], 1794000100, False)
    second = database.get_uuid(saved_file["id"], 1794000200, True)

    assert first != second
    assert connection.execute(
        "SELECT count(*) FROM certificates WHERE id = ?",
        (saved_file["id"],),
    ).fetchone() == (2,)


def test_get_uuid_missing_file(connection):
    with pytest.raises(KeyError, match="Регистрация файла не найдена"):
        database.get_uuid(999, 1794000100, False)
    assert connection.execute(
        "SELECT count(*) FROM certificates"
    ).fetchone() == (0,)


def test_get_certificate(connection, saved_file):
    for reveal_fullname in (0, 1):
        for is_anonymous in (False, True):
            certificate_uuid = str(uuid4())
            connection.execute(
                "UPDATE files SET reveal_fullname = ? WHERE id = ?",
                (reveal_fullname, saved_file["id"]),
            )
            connection.execute(
                "INSERT INTO certificates VALUES (?, ?, ?, ?)",
                (
                    saved_file["id"],
                    certificate_uuid,
                    1794000100,
                    int(is_anonymous),
                ),
            )
            connection.commit()

            result = database.get_certificate(certificate_uuid)
            expected = saved_file.copy()
            expected["reveal_fullname"] = reveal_fullname
            expected["uuid"] = certificate_uuid
            expected["issued_at"] = 1794000100
            expected["is_anonymous"] = int(is_anonymous)

            assert result == expected


def test_get_certificate_missing(connection):
    with pytest.raises(KeyError, match="Справка не найдена"):
        database.get_certificate("missing-uuid")


def test_get_certificate_missing_file(connection):
    connection.execute(
        "INSERT INTO certificates VALUES (?, ?, ?, ?)",
        (999, "orphan-uuid", 1794000100, 0),
    )
    connection.commit()

    with pytest.raises(KeyError, match="Регистрация файла не найдена"):
        database.get_certificate("orphan-uuid")
