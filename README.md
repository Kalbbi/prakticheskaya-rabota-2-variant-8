# Практическая работа №3

**Вариант:** 8

## Описание проекта

Разработка системы обработки вычислительных заданий с CLI-инструментом и HTTP API.

## Реализованные компоненты

1. CLI-инструмент — вычисление хешей файлов с использованием Argon2id.
2. HTTP API — Flask и Basic Auth.
3. API-клиент для взаимодействия с сервером.
4. Хранение данных — SQLite и SQLAlchemy ORM.
5. Тестирование — pytest, Hypothesis и Model-Based Testing.

## Структура проекта

- src/cli/ — CLI-инструмент.
- src/api/ — HTTP API, маршруты, конфигурация и клиент.
- src/models/ — модели и хранение данных.
- tests/api/ — тесты HTTP API.
- tests/stateful/ — тесты на основе моделей состояний.

## Запуск тестов

```powershell
python -m pytest -v
python -m flake8 src tests
```

## Используемые технологии

- Python
- Flask
- Argon2id
- SQLAlchemy
- SQLite
- pytest
- Hypothesis
- coverage
- flake8
