from pathlib import Path


def register_filename_check(filename: str) -> dict:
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
        return {
            "status": "failed",
            "message": "File must have only one extension",
        }
    if not (suffixes[0] in supported_formats):
        return {
            "status": "failed",
            "message": f"File must have one of this extensions: {
                supported_formats
            }",
        }

    return {"status": "ok", "message": ""}
