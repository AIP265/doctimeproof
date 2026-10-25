from flask import Blueprint

web_bp = Blueprint('web', __name__)

from src.backend.web import routes
