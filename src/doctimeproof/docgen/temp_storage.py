import os
import tempfile
from pathlib import Path

BASE_STORAGE_DIR = Path(tempfile.gettempdir()) / "doctimeproof"


def _get_named_storage_file(name: str) -> Path:
    """Возвращает путь до временного файла с указанным именем.

    :param name: Имя файла с расширением
    :type name: str
    :return: Путь до файла в временном хранилище
    :rtype: Path
    """
    os.makedirs(BASE_STORAGE_DIR, exist_ok=True)
    return BASE_STORAGE_DIR / name


def get_base_storage_dir() -> Path:
    """Возвращает адрес временного хранилища документов (справок и подписей)

    :return: Адрес хранилища
    :rtype: Path
    """
    os.makedirs(BASE_STORAGE_DIR, exist_ok=True)
    return BASE_STORAGE_DIR
