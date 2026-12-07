Модуль backend.web
==================

Пакет ``backend.web`` содержит blueprint пользовательских страниц. Blueprint
подключается без URL-префикса.

Страницы
--------

* ``GET /`` — главная страница;
* ``GET /register`` — форма регистрации документа;
* ``GET /verify`` — форма проверки справки по UUID или подписи;
* ``GET /check`` — форма проверки уникальности файла.

Обработчики страниц только выбирают соответствующий HTML-шаблон и возвращают
его как ответ Flask. Отправка форм выполняется JavaScript-кодом страниц через
маршруты из :mod:`backend.api`.

Документация обработчиков
-------------------------

.. automodule:: backend.web.routes
   :members:
   :show-inheritance:
   :undoc-members:

Module contents
---------------

.. automodule:: backend.web
   :members:
   :show-inheritance:
   :undoc-members:
