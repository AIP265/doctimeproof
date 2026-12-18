import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import tomli_w
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "config.toml"


class GeneralConfig(BaseModel):
    organization_name: str = Field(description="Название организации")
    data_folder: Path = Field(
        default=Path("data/"),
        description="Папка для сохранения данных (относительно корня проекта)",
    )


class FontsConfig(BaseModel):
    base_dir: Path = Field(
        default=Path("fonts/"),
        description="Папка шрифтов относительно корня проекта",
    )
    regular_font: str = Field(
        default="DejaVuSans.ttf", description="Файл основного (regular) шрифта"
    )
    bold_font: str = Field(
        default="DejaVuSans-Bold.ttf", description="Файл жирного шрифта"
    )


class ServerConfig(BaseModel):
    host: str = Field(default="127.0.0.1", description="Хост сервера")
    port: int = Field(default=5000, description="Порт сервера", gt=0, lt=65536)


class CertificateConfig(BaseModel):
    ca_common_name: str = Field(
        description="Имя (CN) корневого сертификата подписи"
    )
    signing_common_name: str = Field(
        description="Имя (CN) конечного сертификата подписи"
    )


@dataclass
class CertificateFullConfig:
    ca_common_name: str
    signing_common_name: str
    organization_name: str


class Config(BaseModel):
    general: GeneralConfig
    fonts: FontsConfig
    server: ServerConfig
    certificate: CertificateConfig


def _read_config() -> Config:
    with open(CONFIG_PATH, "rb") as f:
        data = tomllib.load(f)
    return Config(**data)


def _write_config(conf: Config):
    with open(CONFIG_PATH, "wb") as f:
        tomli_w.dump(conf.model_dump(mode="json"), f)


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
        "Папка со шрифтами для справки (относительно корня проекта)",
        fonts.base_dir,
    )
    regular_font = _prompt_user(
        "Файл основного (regular) шрифта", fonts.regular_font
    )
    bold_font = _prompt_user("Файл жирного шрифта", fonts.bold_font)
    host = _prompt_user("Хост сервера", server.host)
    port = _prompt_user("Порт сервера", server.port, "int")

    ca_default_cn = f"Doctimeproof {org_name} Root CA"
    cert_default_cn = f"Doctimeproof {org_name}"

    ca_name = _prompt_user(
        "Название (CN) корневого сертификата", ca_default_cn
    )
    cert_name = _prompt_user(
        "Название (CN) конечного сертификата", cert_default_cn
    )

    if data_folder is not None:
        general.data_folder = Path(data_folder)
    if fonts_folder is not None:
        fonts.base_dir = Path(fonts_folder)
    if regular_font is not None:
        fonts.regular_font = regular_font
    if bold_font is not None:
        fonts.bold_font = bold_font
    if host is not None:
        server.host = host
    if port is not None:
        server.port = port

    certificate = CertificateConfig(
        ca_common_name=(ca_name if ca_name is not None else ca_default_cn),
        signing_common_name=(
            cert_name if cert_name is not None else cert_default_cn
        ),
    )

    return Config(
        general=general, fonts=fonts, server=server, certificate=certificate
    )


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
    config.general.data_folder = PROJECT_ROOT / config.general.data_folder
    config.fonts.base_dir = PROJECT_ROOT / config.fonts.base_dir
    return config


def get_full_certificate_config() -> CertificateFullConfig:
    """Возвращает полную конфигурацию для генерации
    сертификатов ЭП (название организации, CN CA, CN конечного)

    :return: Полная конфигурация для сертификатов ЭП
    :rtype: CertificateFullConfig
    """
    config = _get_config()
    return CertificateFullConfig(
        organization_name=config.general.organization_name,
        ca_common_name=config.certificate.ca_common_name,
        signing_common_name=config.certificate.signing_common_name,
    )


def _get_config() -> Config:
    global config
    if "config" not in globals():
        config = _load_config()
    return config


def __getattr__(name: str) -> Config:
    if name == "config":
        return _get_config()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


if __name__ == "__main__":
    print("=== Актуальная конфигурация ===")
    print(_get_config())
