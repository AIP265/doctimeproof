Модуль криптографии
=====================

Назначение
------------

Пакет ``crypto`` создает x509 сертификаты, формирует
электронные подписи файлов и проверяет подписи справок.

Для подписания используется ECDSA P-256 с SHA-256.
Подпись сохраняется отдельно от исходного файла в контейнере
PKCS#7 в формате DER.

Порядок использования
----------------------

#. Подготовить CA и сертификат подписанта с помощью
   :func:`crypto.generate_certificate.generate_certificates`.
#. Получить сведения о последнем корректном сертификате через
   :func:`crypto.getting_cert_info.get_latest_signing_certificate_info`.
#. Создать подпись с помощью
   :func:`crypto.signing.get_report_signature`.
#. Проверить справку и подпись через
   :func:`crypto.verification.verify_signature`.

Хранение сертификатов
---------------------

Сертификаты и ключи находятся внутри каталога,
заданного параметром ``general.data_folder``:

* ``certs/ca/`` — сертификат и ключи CA;
* ``certs/sign_certs/certN/`` — сертификаты и ключи подписантов.

Сертификаты сохраняются в формате PEM.
Срок действия CA составляет 3650 дней, сертификата
подписанта — 365 дней.

.. important::

   При пересоздании CA удаляются прежние сертификаты
   подписантов. Подписи, созданные с использованием прежнего CA,
   не пройдут проверку с новым CA.

Подмодули
----------

crypto.checking\_certificate module
-----------------------------------

Проверка корректности сертификата

.. automodule:: crypto.checking_certificate
   :members:
   :show-inheritance:
   :undoc-members:

crypto.generate\_certificate module
-----------------------------------

Подготовка CA сертификата и сертификата подписанта
при запуске приложение

.. automodule:: crypto.generate_certificate
   :members:
   :show-inheritance:
   :undoc-members:

crypto.getting\_cert\_info module
---------------------------------

Получение информации сертификата

.. automodule:: crypto.getting_cert_info
   :members:
   :show-inheritance:
   :undoc-members:

crypto.loading\_certificate module
----------------------------------

Загрузка сертификата из файла

.. automodule:: crypto.loading_certificate
   :members:
   :show-inheritance:
   :undoc-members:

crypto.signing module
---------------------

Создание PKCS#7 подписи файла

.. automodule:: crypto.signing
   :members:
   :show-inheritance:
   :undoc-members:

crypto.verification module
--------------------------

Проверка корректности PKCS#7 подписи

.. automodule:: crypto.verification
   :members:
   :show-inheritance:
   :undoc-members:

Module contents
---------------

.. automodule:: crypto
   :members:
   :show-inheritance:
   :undoc-members:
