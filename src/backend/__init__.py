from flask import Flask


app = Flask(__name__)

# app.config['UPLOAD_FOLDER'] = tempfile.gettempdir() + '/doctimeproof/'

from backend.web import web_bp
from backend.api import api_bp

app.register_blueprint(web_bp)
app.register_blueprint(api_bp, url_prefix='/api/v1')
