from backend import initialize
from db import init_db

if __name__ == "__main__":
    # Standart Flask app.run function
    init_db()
    initialize().run()
