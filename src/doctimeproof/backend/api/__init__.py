from flask import Blueprint

api_bp = Blueprint("api", __name__)

from doctimeproof.backend.api import routes  # noqa: E402 F401
