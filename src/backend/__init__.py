from flask import Flask

from src.backend.web import web_bp
from src.backend.api import api_bp


def initialize_app():
    app = Flask(__name__)

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix='/api/v1')

    return app
