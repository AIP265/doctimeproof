from flask import Blueprint

api_bp = Blueprint("api", __name__)

from backend.api import routes  # noqa: E402 F401
