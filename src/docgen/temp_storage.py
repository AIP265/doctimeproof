import os
import tempfile
from pathlib import Path

BASE_STORAGE_DIR = Path(tempfile.gettempdir()) / "doctimeproof"


def _get_named_storage_file(name: str) -> str:
    """Возвращает путь до временного файла с указанным именем

    :param name: Имя файла с расширением
    :type name: str
    :return: Путь до файла в временном хранилище
    :rtype: str
    """
    os.makedirs(BASE_STORAGE_DIR, exist_ok=True)
    return str(BASE_STORAGE_DIR / name)
