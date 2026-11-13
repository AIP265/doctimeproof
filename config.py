import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import tomli_w
from pydantic import BaseModel, Field

CONFIG_PATH = Path(__file__).parent / "config.toml"


class GeneralConfig(BaseModel):
    """Секция "general" конфигурационного файла"""

    organization_name: str = Field(description="Название организации")
    """Название организации"""

    data_folder: Path = Field(
        default=Path("data/"),
        description="Папка для сохранения данных (относительно корня проекта)",
    )
    """Путь до папки для сохранения данных"""


class FontsConfig(BaseModel):
    """Секция "fonts" конфигурационного файла"""

    base_dir: Path = Field(
        default=Path("fonts/"),
        description="Папка с шрифтами справки (относительно корня проекта)",
    )
    """Путь до папки с шрифтами для справки"""

    regular_font: str = Field(
        default="DejaVuSans.ttf", description="Файл основного (regular) шрифта"
    )
    """Файл основного (regular) шрифта"""

    bold_font: str = Field(
        default="DejaVuSans-Bold.ttf", description="Файл жирного шрифта"
    )
    """Файл жирного шрфита"""


class ServerConfig(BaseModel):
    """Секция "server" конфигурационного файла"""

    host: str = Field(default="127.0.0.1", description="Хост сервера")
    """Хост сервера"""

    port: int = Field(default=5000, description="Порт сервера", gt=0, lt=65536)
    """Порт сервера"""


class CertificateConfig(BaseModel):
    """Секция "certificate" конфигурационного файла"""

    ca_common_name: str = Field(
        description="Имя (CN) корневого сертификата подписи"
    )
    """Имя (CN) корневого сертификата подписи"""

    signing_common_name: str = Field(
        description="Имя (CN) конечного сертификата подписи"
    )
    """Имя (CN) конечного сертификата подписи"""


@dataclass
class CertificateFullConfig:
    """Полная конфигурация сертификатов ЭП"""

    ca_common_name: str
    """Имя (CN) корневого сертификата подписи"""

    signing_common_name: str
    """Имя (CN) конечного сертификата подписи"""

    organization_name: str
    """Название организации"""


class Config(BaseModel):
    """Класс конфигурационного файла config.toml"""

    general: GeneralConfig
    """Основные параметры"""

    fonts: FontsConfig
    """Параметры шрифтов для справки"""

    server: ServerConfig
    """Параметры сервера"""

    certificate: CertificateConfig
    """Параметры сертификатов ЭП"""


def _read_config() -> Config:
    """Парсит конфигурационный файл config.toml

    :raises: FileNotFoundError:
        Если конфигурационный файл не найден
    :raises: pydantic.ValidationError (ValueError):
        Если данные не соответствуют модели
    :raises: tomllib.ValidationError (ValueError):
        Если файл не соответствует формату TOML
    :return: Конфигурация из файла
    :rtype: Config
    """
    with open(CONFIG_PATH, "rb") as f:
        data = tomllib.load(f)
    return Config(**data)


def _write_config(conf: Config):
    """Записывает конфигурацию в файл

    :param conf: Конфигурация для записи
    :type conf: Config
    """
    with open(CONFIG_PATH, "wb") as f:
        tomli_w.dump(conf.model_dump(mode="json"), f)


def _prompt_user(
    field_name: str, default: str | None = None, value_type: str = "str"
) -> str | int | None:
    """Запрашивает поле у пользователя (для интерактивного создания
    конфигурации)

    :param field_name: Название поля (понятное для человека)
    :type field_name: str
    :param default: Значение по умолчанию (None — поле
        обязательно), defaults to None
    :type default: str | None, optional
    :param value_type: Тип поля (str / int), defaults to "str"
    :type value_type: str, optional
    :return: Полученное значение поля
    :rtype: str | int | None
    """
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
    """Запрашивает актуальную конфигурацию у пользователя
    в интерактивном режиме

    :return: Конфигурация, заполненная пользователем
    :rtype: Config
    """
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

    ca_default_cn = f"Сервис подтверждения авторства — {org_name} — Root CA"
    cert_default_cn = f"Сервис подтверждения авторства — {org_name}"

    ca_name = _prompt_user(
        "Название (CN) корневого сертификата", ca_default_cn
    )
    cert_name = _prompt_user(
        "Название (CN) конечного сертификата", cert_default_cn
    )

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
    """Полностью загружает конфигурацию, решая проблемы
    с её отсутствием или некорректностью

    :return: Актуальная конфигурация
    :rtype: Config
    """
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


def get_full_certificate_config() -> CertificateFullConfig:
    """Возвращает полную конфигурацию для генерации
    сертификатов ЭП (название организации, CN CA, CN конечного)

    :return: Полная конфигурация для сертификатов ЭП
    :rtype: CertificateFullConfig
    """
    return CertificateFullConfig(
        organization_name=config.general.organization_name,
        ca_common_name=config.certificate.ca_common_name,
        signing_common_name=config.certificate.signing_common_name,
    )


config = _load_config()
"""Актуальная конфигурация"""

if __name__ == "__main__":
    print("=== Актуальная конфигурация ===")
    print(config)
