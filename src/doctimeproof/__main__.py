import ipaddress

from config import config

from doctimeproof.backend import initialize
from doctimeproof.crypto.generate_certificate import generate_certificates
from doctimeproof.db import init_db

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

    try:
        host_address = ipaddress.ip_address(config.server.host)
    except ValueError:
        print("Адрес хоста должен быть валидным IPv4 или IPv6 адресом")

    initialize().run(host=config.server.host, port=config.server.port)
