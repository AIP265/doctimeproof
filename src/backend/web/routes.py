from flask import render_template, request
from werkzeug.utils import secure_filename

from src.backend.web import web_bp


@web_bp.route('/', methods=['GET'])
def home_page():
    if request.method == 'GET':
        return render_template(f'home.html')
