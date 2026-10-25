from datetime import datetime


def generate_reference(
    uuid: str,
    hash: str,
    register_timestamp: datetime,
    full_name: str | None = None,
    date_of_birth: str | None = None,
):
    """Генерирует PDF справки о регистрации файла

    :param uuid: UUID справки
    :type uuid: str
    :param hash: Хеш файла, о котором выдается справка
    :type hash: str
    :param register_timestamp: Дата и время регистрации файла
    :type register_timestamp: datetime
    :param full_name: Полные ФИО автора файла (None для анонимной справки)
    :type full_name: str | None, optional
    :param date_of_birth: Дата рождения автора файла (None для анонимной справки)
    :type date_of_birth: str | None, optional
    """
    ...
