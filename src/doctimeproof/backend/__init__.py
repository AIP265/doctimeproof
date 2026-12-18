from flask import Flask

from doctimeproof.backend.api import api_bp
from doctimeproof.backend.web import web_bp


def initialize() -> Flask:
    """Инициализация сервера.

    Производится создание объекта класса Flask и настройка шаблонов
    путей.

    :return: Объект стандартного класса Flask
    :rtype: Flask
    """
    app = Flask(__name__)

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    return app
