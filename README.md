gRPC_Glossary
Глоссарий терминов ВКР
gRPC Glossary API
REST API для управления глоссарием терминов с использованием gRPC, Protobuf и SQLite.
Функциональность
CRUD операции:

CreateTerm - создание нового термина
GetTerm - получение термина по ID
ListTerms - получение списка терминов с пагинацией
UpdateTerm - обновление существующего термина
DeleteTerm - удаление термина

Дополнительные возможности:

SearchTerms - поиск терминов по ключевому слову
GetCategories - получение списка всех категорий
Пагинация (skip, limit параметры)
Фильтрация по категориям
Проверка уникальности терминов

Технологии

gRPC - высокопроизводительный RPC фреймворк
Protobuf - бинарный формат сериализации данных
SQLAlchemy - ORM для работы с базой данных
SQLite - легковесная база данных

Быстрый старт
1. Установка зависимостей
Bashpython -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt
2. Генерация protobuf кода
Bashpython -m grpc_tools.protoc \
-I=src/protos \
--python_out=src/generated \
--pyi_out=src/generated \
--grpc_python_out=src/generated \
src/protos/glossary.proto
Исправьте импорт в src/generated/glossary_pb2_grpc.py:
Замените: import glossary_pb2 as glossary__pb2
На: from . import glossary_pb2 as glossary__pb2
3. Запуск сервера
Bashpython src/server.py
4. Тестирование клиентом (в другом терминале)
Bashpython src/client.py
API Методы

CreateTerm - создание термина
GetTerm - получение термина по ID
ListTerms - список с пагинацией
UpdateTerm - обновление термина
DeleteTerm - удаление термина
SearchTerms - поиск по ключевому слову
GetCategories - список категорий

Так же был выполнен скрипт с добавлением терминов того же вида, что и для сервиса на FASTAPI