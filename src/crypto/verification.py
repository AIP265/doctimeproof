from pathlib import Path


def verify(report_path: Path, sign_path: Path) -> tuple[bool, str | dict]: ...
