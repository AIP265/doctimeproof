"""Вычисление SHA-256 содержимого файла."""

import hashlib
from pathlib import Path


def calculate_hash(file_path: Path) -> bytes:
    """Вычисляет SHA-256 содержимого файла.

    Файл полностью считывается в память. Результат зависит от
    содержимого файла, а не от его имени.

    :param file_path: Путь к файлу.
    :type file_path: Path
    :return: SHA-256 файла в виде 32 байтов.
    :rtype: bytes
    :raises FileNotFoundError: Если файл отсутствует.
    :raises PermissionError: Если отсутствует доступ к файлу.
    :raises OSError: При других ошибках чтения файла.
    """
    return hashlib.sha256(file_path.read_bytes()).digest()
