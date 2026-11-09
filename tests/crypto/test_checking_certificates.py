from datetime import datetime, timedelta
from pathlib import Path

from pytest import raises

import crypto.generate_certificate as gen_certs
from crypto.generate_certificate import (
    _check_existing_certficate,
    generate_certificates,
)
from crypto.loading_certificate import _load_certificate


def test_regular_checking():

    org_name = "Test Organization"
    cn = "Test CA Common Name"
    sign_cn = "Test Signing Common Name"
    generate_certificates(org_name, cn, sign_cn)

    ca_path = Path("data/certs/ca")
    sign_path = Path("data/certs/sign_certs/cert0")

    assert _check_existing_certficate(ca_path, "ca")
    assert _check_existing_certficate(sign_path, "signer")


def test_checking_exceptions():

    org_name = "Test Organization"
    cn = "Test Common Name"
    sign_cn = "Test Signing Common Name"
    generate_certificates(org_name, cn, sign_cn)

    ca_path = Path("data/certs/ca")

    with raises(ValueError):
        _check_existing_certficate(ca_path, "sign")


def test_ca_validity_without_year_reserve(monkeypatch):
    generate_certificates("Test Organization", "Test CA", "Test Signer")

    ca_path = Path("data/certs/ca")
    certificate = _load_certificate(ca_path / "ca.crt")

    current_time = certificate.not_valid_after_utc - timedelta(days=180)

    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return current_time.astimezone(tz)

    monkeypatch.setattr(gen_certs, "datetime", FixedDatetime)

    assert (
        _check_existing_certficate(ca_path, "ca", check_future_date=False)
        is True
    )

    assert (
        _check_existing_certficate(ca_path, "ca", check_future_date=True)
        is False
    )
    current_time = certificate.not_valid_after_utc + timedelta(seconds=1)

    assert (
        _check_existing_certficate(ca_path, "ca", check_future_date=False)
        is False
    )

    assert (
        _check_existing_certficate(ca_path, "ca", check_future_date=True)
        is False
    )
