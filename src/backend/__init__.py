from flask import Flask
import tempfile

from backend.web import web_bp
from backend.api import api_bp


app = Flask(__name__)

app.register_blueprint(web_bp)
app.register_blueprint(api_bp, url_prefix='/api/v1')

# app.config['UPLOAD_FOLDER'] = tempfile.gettempdir() + '/doctimeproof/'
