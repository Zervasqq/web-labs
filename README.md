# Backend Labs

## Стек технологий

* **Язык:** Python 3.11
* **Фреймворк:** FastAPI, Uvicorn, Pydantic v2
* **База данных и миграции:** PostgreSQL 16, SQLAlchemy 2.0, Alembic
* **Контейнеризация и веб-сервер:** Docker, Docker Compose, Nginx (reverse proxy, HTTPS, статика)
* **Аутентификация и безопасность:** JWT (`PyJWT`), `bcrypt`, RBAC, CORS, rate limiting
* **Тестирование:** Pytest, `pytest-cov`, HTTPX (`TestClient`)

## Список лабораторных работ

* **lab1** — Базовый HTTP-сервер на FastAPI и контейнеризация в Docker / Docker Compose.
* **lab2** — REST API (CRUD) для сущности `User` с фильтрацией и проверкой корректности запросов.
* **lab3** — Валидация входных данных через Pydantic, конфигурация (`pydantic-settings`) и единая обработка ошибок.
* **lab4** — Слоистая архитектура (`Handler / Service / Repository`) и подключение PostgreSQL через SQLAlchemy.
* **lab5** — Автоматическое тестирование: unit-тесты (моки) и интеграционные тесты (`TestClient`, покрытие кода > 90%).
* **lab6** — JWT-аутентификация (`bcrypt` + `PyJWT`), миграции схемы БД через Alembic, параметризованные запросы и профили пользователей.
* **lab7** — Транзакции, защита от конкурентных изменений (optimistic locking по `version` и `with_for_update`), индексы, оптимизация `N+1` (`selectinload`) и замер времени запросов.
* **lab8** — Nginx как reverse proxy, раздача статики (`/static/`), HTTPS (TLS), защита от SQL-инъекций, проверка прав доступа (RBAC) и настройка CORS.

## Как запустить любую лабораторную

1. Перейдите в папку с нужной лабораторной:
   ```bash
   cd labX
   ```
   *(где `X` — номер лабораторной от `1` до `8`)*

2. Для **lab8** перед первым запуском сгенерируйте локальный TLS-сертификат для `localhost` (в Windows `cmd.exe`):
   ```cmd
   mkdir nginx\certs
   docker run --rm -v "%cd%\nginx\certs:/certs" alpine/openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /certs/localhost.key -out /certs/localhost.crt -subj "/CN=localhost"
   ```

3. Соберите и запустите контейнеры:
   ```bash
   docker compose up --build -d
   ```

4. Приложение будет доступно по адресу:
   * Для **lab1 – lab7**: `http://localhost:8000/docs`
   * Для **lab8** (через Nginx + HTTPS): `https://localhost/docs` и статика `https://localhost/static/index.html`

## Как запустить тесты

В папке с лабораторной (`lab5` – `lab8`) выполните:

```bash
docker compose build
docker compose run --rm api pytest
```

## Примечания

* Для работы необходим установленный Docker Desktop.
* Перед запуском новой лабораторной остановите контейнеры предыдущей (`docker compose down`), чтобы освободить порты `8000`, `5432`, `80` и `443`.
