from flask import Blueprint

web_bp = Blueprint('web', __name__)

from backend.web import routes
