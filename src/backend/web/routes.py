import flask
from flask import render_template

from backend.web import web_bp


@web_bp.get("/")
def home_page() -> flask.Response:
    """Home-page render

    :return: Home web-page
    :rtype: flask.Response
    """

    return render_template("home.html")


@web_bp.get("/register")
def register_page() -> flask.Response:
    """Register-page render

    :return: Register web-page
    :rtype: flask.Response
    """

    return render_template("register.html")


@web_bp.get("/verify")
def verify_select_page() -> flask.Response:
    """Verify-page render

    :return: Verify web-page
    :rtype: flask.Response
    """

    return render_template("verify.html")


@web_bp.get("/check")
def check_file_page() -> flask.Response:
    """Check-page render

    :return: Check web-page
    :rtype: flask.Response
    """

    return render_template("check.html")
