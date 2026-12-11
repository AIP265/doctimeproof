db package
==========
Пакет отвечает за регистрацию файлов, вычисление SHA-256
и хранение сведений о выданных справках в SQLite.

База содержит таблицы files и certificates.
Папка хранения задаётся параметром general.data_folder.
Имя файла базы database.sqlite3.
Submodules
----------

db.database module
------------------
Модуль предоставляет функции добавления и поиска регистраций
файлов, создания UUID и получения сведений о справках.

Файлы доступны по ID и SHA-256, справки по UUID.
Правила показа персональных данных применяет бэкенд
на основе возвращённых флагов reveal_fullname
и is_anonymous.

.. automodule:: db.database
   :members:
   :show-inheritance:
   :undoc-members:

db.hashing module
-----------------
Модуль вычисляет SHA-256 содержимого файла.
Результат возвращается в виде 32 байтов и используется
для поиска зарегистрированных файлов и проверки дубликатов.

.. automodule:: db.hashing
   :members:
   :show-inheritance:
   :undoc-members:

Module contents
---------------

Пакет определяет путь к базе данных и предоставляет
функцию init_db() для создания папки хранения и таблиц.
Её необходимо вызвать перед первым обращением к записям.

.. automodule:: db
   :members:
   :show-inheritance:
   :undoc-members:
