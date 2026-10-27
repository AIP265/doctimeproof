import flask
from flask import render_template

from backend.web import web_bp


@web_bp.get("/")
def home_page() -> flask.Response:
    return render_template("home.html")


@web_bp.get("/register")
def register_page() -> flask.Response:
    return render_template("register.html")


@web_bp.get("/verify")
def verify_select_page() -> flask.Response:
    return render_template("verify.html")


@web_bp.get("/check")
def check_file_page() -> flask.Response:
    return render_template("check.html")
