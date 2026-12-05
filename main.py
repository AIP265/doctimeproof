import ipaddress

from backend import initialize
from config import config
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

    separated_host = config.server.host.split(".")
    if len(separated_host) != 4:
        print("Адрес хоста должен быть IPv4 адресом, состоящим из 4 октетов")
        exit(1)
    elif (
        not isinstance(
            ipaddress.ip_address(config.server.host), ipaddress.IPv6Address
        )
    ) or (separated_host[0] != "127" and config.server.host != "0.0.0.0"):
        print(
            "Сервер возможно запустить только на адресах подсети 127.0.0.0/8, "
            "на адресе 0.0.0.0 или IPv6 адресах"
        )
        exit(1)

    initialize().run(host=config.server.host, port=config.server.port)
