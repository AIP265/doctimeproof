import flask
from flask import render_template

from backend.web import web_bp


@web_bp.route("/", methods=["GET"])
def home_page() -> flask.Response:
    return render_template("home.html")


@web_bp.route("/register")
def register_page() -> flask.Response:
    return render_template("register.html")


@web_bp.route("/verify")
def verify_select_page() -> flask.Response:
    return render_template("verify.html")


@web_bp.route("/check")
def check_file_page() -> flask.Response:
    return render_template("check.html")
