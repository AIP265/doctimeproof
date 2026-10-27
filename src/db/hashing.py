import hashlib
from pathlib import Path


def calculate_hash(file_path: Path) -> bytes:
    return hashlib.sha256(file_path.read_bytes()).digest()
