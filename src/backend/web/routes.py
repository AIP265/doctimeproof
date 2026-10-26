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


@web_bp.route("/verify/by-uuid")
def verify_by_uuid_page():
    if request.method == "GET":
        uuid = request.args.get("uuid")
        if uuid == "":
            return render_template(
                "verify_by_uuid.html", uuid="You've not set up uuid"
            )

        return render_template("verify_by_uuid.html", uuid=uuid)
    else:
        return "You're doing something strange..."


@web_bp.route("/verify/by-signature")
def verify_by_signature_page():
    if request.method == "GET":
        return render_template("verify_by_signature.html")
    else:
        return "You're doing something strange..."


@web_bp.route("/check")
def check_file_page():
    if request.method == "GET":
        return render_template("check.html")
    else:
        return "You're doing something strange..."
