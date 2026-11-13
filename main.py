from backend import initialize
from crypto.generate_certificate import generate_certificates
from db import init_db

if __name__ == "__main__":
    init_db()

    try:
        generate_certificates()
    except PermissionError as pe:
        print(pe.args[0])
        exit(1)
    except OSError as oe:
        print(oe.args[0])
        exit(1)
    except ValueError as va:
        print(va.args[0])
        exit(1)

    # Standart Flask app.run function
    initialize().run()
