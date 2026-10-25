from flask import jsonify

from backend.api import api_bp


@api_bp.route('/status')
def check_status():
    return jsonify({'status': 'Ok'})
