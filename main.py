from backend import initialize
from crypto.generate_certificate import generate_certificates
from db import init_db

if __name__ == "__main__":
    init_db()
    generate_certificates()

    # Standart Flask app.run function
    initialize().run()
