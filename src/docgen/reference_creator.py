def create_reference(file_id: int, is_anonymous: bool = False):
    """Создаёт новую справку, получает UUID для неё, формирует и возвращает подписанный PDF-файл справки

    :param is_anonymous: True, если справка должна быть анонимной
    :type is_anonymous: bool
    :param file_id: ID записи о файле в БД
    :type file_id: int
    """
    ...
    