import sys
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

import tomli_w

CONFIG_PATH = Path(__file__).parent / "config.toml"


@dataclass
class GeneralConfig:
    organization_name: str
    data_folder: str = "data/"


@dataclass
class FontsConfig:
    base_dir: str = "fonts/"
    regular_font: str = "DejaVuSans.ttf"
    bold_font: str = "DejaVuSans-Bold.ttf"


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    port: int = 5000


@dataclass
class CertificateConfig:
    ca_common_name: str
    signing_common_name: str


@dataclass
class Config:
    general: GeneralConfig
    fonts: FontsConfig
    server: ServerConfig


def _read_config() -> Config:
    with open(CONFIG_PATH, "rb") as f:
        data = tomllib.load(f)
    return Config(
        GeneralConfig(**data["general"]),
        FontsConfig(**data["fonts"]),
        ServerConfig(**data["server"]),
    )


def _write_config(conf: Config):
    with open(CONFIG_PATH, "wb") as f:
        tomli_w.dump(asdict(conf), f)


def _prompt_user(
    field_name: str, default: str | None = None, value_type: str = "str"
) -> str | int | None:
    while True:
        subtitle = f" (по умолчанию: {default})" if default else ""
        value = input(f"{field_name}{subtitle}: ").strip()
        if default is None and not value:
            print("Поле обязательное.")
            continue
        if not value:
            return None
        if value_type == "int":
            try:
                value = int(value)
            except ValueError:
                print("Значение должно быть числом.")
                continue
        return value


def _interactive_config() -> Config:
    org_name = _prompt_user("Название организации")

    general = GeneralConfig(organization_name=org_name)
    fonts = FontsConfig()
    server = ServerConfig()

    data_folder = _prompt_user(
        "Папка для сохранения данных", general.data_folder
    )
    fonts_folder = _prompt_user(
        "Папка со шрифтами для справки (относительно папки ./docgen/)",
        fonts.base_dir,
    )
    regular_font = _prompt_user(
        "Файл основного (regular) шрифта", fonts.regular_font
    )
    bold_font = _prompt_user("Файл жирного шрифта", fonts.bold_font)
    host = _prompt_user("Хост сервера", server.host)
    port = _prompt_user("Порт сервера", server.port, "int")

    if data_folder is not None:
        general.data_folder = data_folder
    if fonts_folder is not None:
        fonts.base_dir = fonts_folder
    if regular_font is not None:
        fonts.regular_font = regular_font
    if bold_font is not None:
        fonts.bold_font = bold_font
    if host is not None:
        server.host = host
    if port is not None:
        server.port = port
    return Config(general, fonts, server)


# TODO:добавить понятные сообщения об ошибках
def _load_config() -> Config:
    try:
        config = _read_config()
    except (TypeError, ValueError) as e:
        print("Не удаётся загрузить конфигурацию:", e)
        yn = input("Вы хотите заново создать конфигурационный файл? (y/N) ")
        if yn.lower() == "y":
            config = _interactive_config()
            _write_config(config)
        else:
            sys.exit(1)
    except FileNotFoundError:
        print(
            "Файл конфигурации не найден. Заполните поля "
            + "ниже, чтобы его создать"
        )
        config = _interactive_config()
        _write_config(config)
    return config


config = _load_config()

if __name__ == "__main__":
    print(config)
