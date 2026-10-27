from flask import render_template, request

from backend.web import web_bp


@web_bp.route("/", methods=["GET"])
def home_page():
    if request.method == "GET":
        return render_template("home.html")
    else:
        return "You're doing something strange..."


@web_bp.route("/register")
def register_page():
    if request.method == "GET":
        return render_template("register.html")
    else:
        return "You're doing something strange..."


@web_bp.route("/verify")
def verify_select_page():
    if request.method == "GET":
        return render_template("verify.html")
    else:
        return "You're doing something strange..."


@web_bp.route("/check")
def check_file_page():
    if request.method == "GET":
        return render_template("check.html")
    else:
        return "You're doing something strange..."
