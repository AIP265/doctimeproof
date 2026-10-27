from flask import Flask

from backend.api import api_bp
from backend.web import web_bp


def initialize() -> Flask:
    """Инициализация сервера

    Производится создание объекта класса Flask и настройка шаблонов путей.

    :return: Объект стандартного класса Flask
    :rtype: Flask
    """

    app = Flask(__name__)

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    # app.config['UPLOAD_FOLDER'] = tempfile.gettempdir() + '/doctimeproof/'

    return app
