import shutil
from pathlib import Path

from doctimeproof.crypto.checking_certificate import _check_certficate
from doctimeproof.crypto.generate_certificate import _generate_signing_cert
from tests.crypto.test_generating_and_loading_ca_certificate import (
    create_test_ca,
)


def prepare_test_certs_dir():
    create_test_ca()
    path = Path("data/certs/sign_certs")
    if path.exists():
        shutil.rmtree(path)
    path.mkdir()


def test_generating_signing_cert():
    prepare_test_certs_dir()
    _generate_signing_cert()
    assert _check_certficate(
        Path("data/certs/sign_certs/cert0"),
        "signer",
    )


def test_generates_next_certificate():
    prepare_test_certs_dir()

    _generate_signing_cert()
    _generate_signing_cert()

    assert Path("data/certs/sign_certs/cert0/signer.crt").is_file()
    assert Path("data/certs/sign_certs/cert1/signer.crt").is_file()
