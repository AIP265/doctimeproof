Модуль backend
==============

Пакет ``backend`` содержит Flask-приложение сервиса, web-страницы и API
для работы с документами, справками и электронными подписями.

Инициализация приложения
-------------------------

Фабрика :func:`backend.initialize` создаёт объект :class:`flask.Flask` и
регистрирует два blueprint-а:

* ``web`` — пользовательские страницы без префикса;
* ``api`` — API с префиксом ``/api/v1``.

Пример запуска приложения:

.. code-block:: python

   from backend import initialize

   app = initialize()
   app.run()

Подмодули
---------

.. toctree::
   :maxdepth: 4

   backend.api
   backend.checkers
   backend.web

Module contents
---------------

.. automodule:: backend
   :members:
   :show-inheritance:
   :undoc-members:
