from flask import Flask, render_template


class Server:
    app = Flask(__name__)

    def __init__(self):
        ...

    def run(self, host='127.0.0.1', port=5000, debug=False):
        self.app.run(host=host, port=port, debug=debug)

    @app.route('/')
    def home_page():
        return render_template(f'home.html')
