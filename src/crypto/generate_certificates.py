from pathlib import Path


def generate_certificates(
    certs_path: Path, organization_name: str, common_name: str
) -> None: ...


def generate_ca_cert(certs_path: Path, organization_name: str) -> None: ...


def generate_signing_cert(
    certs_path: Path, organization_name: str, common_name: str
) -> None: ...
