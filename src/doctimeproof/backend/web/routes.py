import flask
from flask import render_template

from doctimeproof.backend.web import web_bp


@web_bp.get("/")
def home_page() -> flask.Response:
    """Отправка домашней страницы.

    :return: Home web-page
    :rtype: flask.Response
    """
    return render_template("home.html")


@web_bp.get("/register")
def register_page() -> flask.Response:
    """Отправка страницы регистрации.

    :return: Register web-page
    :rtype: flask.Response
    """
    return render_template("register.html")


@web_bp.get("/verify")
def verify_select_page() -> flask.Response:
    """Отправка страницы верификации.

    :return: Verify web-page
    :rtype: flask.Response
    """
    return render_template("verify.html")


@web_bp.get("/check")
def check_file_page() -> flask.Response:
    """Отправка страницы проверки файла на уникальность.

    :return: Check web-page
    :rtype: flask.Response
    """
    return render_template("check.html")
