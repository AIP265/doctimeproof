import pytest


@pytest.mark.parametrize(
    ("path", "expected_text"),
    [
        ("/", "Добро пожаловать"),
        ("/register", "Регистрация документа"),
        ("/verify", "Проверка справки"),
        ("/check", "Проверка уникальности"),
    ],
)
def test_web_pages_are_rendered(client, path, expected_text):
    response = client.get(path)

    assert response.status_code == 200
    assert expected_text.encode() in response.data


def test_unknown_web_page_returns_not_found(client):
    assert client.get("/does-not-exist").status_code == 404
