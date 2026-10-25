from flask import Blueprint

api_bp = Blueprint('api', __name__)

from src.backend.api import routes
