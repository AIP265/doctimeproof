import json
from pathlib import Path
from typing import TypedDict

CONFIG_PATH = Path(__file__).with_name("crypto_config.json")


class ConfigError(OSError):
    """Ошибка чтения или проверки конфигурации криптомодуля."""

    pass


class ConfigDict(TypedDict):
    """Тип данных для информации из
    конфигурационного файла

    :ivar organization_name: Имя организации
    :vartype organization_name: str

    :ivar ca_common_name: Значение ``CN`` для CA
        сертификата
    :vartype ca_common_name: str

    :ivar signing_common_name: Значение ``CN`` для
            сертификата подписанта
    :vartype signing_common_name: str
    """

    organization_name: str
    ca_common_name: str
    signing_common_name: str


def load_config() -> ConfigDict:
    """Загрузка конфигурации модуля криптографии
    из файла

    Возвращает только необходимые ключи и их значения, а не
    все данные из файла.

    :raises KeyError: Если в файле нет нужного ключа
    :raises TypeError: Если тип данных значения в файле
        некорректный
    :raises OSError: Если не удалось открыть или прочитать файл
    :raises json.JSONDecodeError: Если файл содержит некорректный
        JSON

    :return: Данные из файла crypto_config.json
    :rtype: ConfigDict
    """
    with CONFIG_PATH.open(encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise TypeError("Конфигурация должна быть JSON-объектом")

    keys = ["organization_name", "ca_common_name", "signing_common_name"]
    for key in keys:
        if key not in data.keys():
            raise KeyError(f"No {key!r} in config keys")
        elif not isinstance(data[key], str):
            raise TypeError(f"Incorrect type of {key!r}")

    return {
        "organization_name": data["organization_name"],
        "ca_common_name": data["ca_common_name"],
        "signing_common_name": data["signing_common_name"],
    }


def save_config(
    organization_name: str,
    ca_common_name: str,
    signing_common_name: str,
) -> None:
    """Сохраняет конфигурацию модуля
    криптографии в файл


    :param organization_name: Имя организации для поля
        ``O`` в сертификате
    :type organization_name: str
    :param ca_common_name: Значение для поля ``CN`` в CA
        сертификате
    :type ca_common_name: str
    :param signing_common_name: Значение для поля ``CN`` в
        сертификате подписанта
    :type signing_common_name: str

    :raises ValueError: Если значение хотя бы одного из аргументов
        не строковое или пустое
    :raises OSError: Если не удалось записать файл конфигурации
    """
    config = {
        "organization_name": organization_name,
        "ca_common_name": ca_common_name,
        "signing_common_name": signing_common_name,
    }

    for key, value in config.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Некорректное значение {key}")

    CONFIG_PATH.write_text(
        json.dumps(config, ensure_ascii=False, indent=4), encoding="utf-8"
    )
