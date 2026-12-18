Модуль backend.checkers
=======================

Пакет ``backend.checkers`` содержит проверки входных данных, связанных с
загрузкой файлов.

Проверка имени файла
--------------------

Функция :func:`backend.checkers.register_filename_check` анализирует все
расширения имени файла. Допускается ровно одно расширение из списка:
``.txt``, ``.pdf`` и ``.docx``.

Результат возвращается в виде словаря:

.. code-block:: python

   {"status": "ok", "message": ""}

При нескольких расширениях или неподдерживаемом формате возвращается словарь
со статусом ``failed`` и описанием ошибки в поле ``message``.

Module contents
---------------

.. automodule:: backend.checkers
   :members:
   :show-inheritance:
   :undoc-members:
