import pytest

from doctimeproof.backend import initialize


@pytest.fixture
def app():
    app = initialize()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    return app.test_client()
