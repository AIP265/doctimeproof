from pathlib import Path


def register_filename_check(filename: str) -> None:
    """Проверка расширения загружаемого пользователем файла

    Происходит проверка, соответствует ли расширение загружаемого файла
    поддерживаемым, не обладает ли файл несколькими расширениями.

    :param filename: Имя файла с расширением.
    :type filename: str
    :return: Статус о прохождении проверки и сообщение об ошибке
        при наличии.
    :rtype: dict
    """

    supported_formats = (".txt", ".pdf", ".docx")

    suffixes = Path(filename).suffixes

    if len(suffixes) != 1:
        raise TypeError("File must have only one extension")

    if not (suffixes[0] in supported_formats):
        raise TypeError(
            "File must have one of this extensions: " + str(supported_formats)
        )

    return None
