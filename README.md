# Контрольная работа №3

**Студент:** Джумагулов Карим Александрович
**Группа:** ЭФБО-17-24

## Установка

```bash
cd kr3
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск

Каждое приложение запускается из своей папки:

```bash
cd task_6_1 && uvicorn app:app --reload          # Basic Auth: GET /login
cd task_6_2 && uvicorn app:app --reload          # хеширование паролей: POST /register, GET /login
cd task_6_3 && MODE=DEV uvicorn app:app --reload # docs по режиму DEV/PROD
cd task_6_4 && uvicorn app:app --reload          # JWT: POST /login, GET /protected_resource
cd task_6_5 && uvicorn app:app --reload          # JWT + rate-limit: /register, /login
cd task_7_1 && uvicorn app:app --reload          # RBAC (admin/user/guest)
cd task_8_1 && python database.py && uvicorn main:app --reload   # SQLite: POST /register
cd task_8_2 && python database.py && uvicorn main:app --reload   # SQLite CRUD: /todos
```

> Для `task_6_3` скопируйте `.env.example` в `.env` и при необходимости задайте
> `MODE`, `DOCS_USER`, `DOCS_PASSWORD`. Файл `.env` не коммитится.
> Для `task_8_1`/`task_8_2` `python database.py` создаёт таблицу один раз
> (на старте приложения таблица также создаётся через `IF NOT EXISTS`).

## Примеры проверки (curl)

```bash
# 6.1 — Basic Auth
curl -u admin:secret http://localhost:8000/login        # 200 + секрет
curl http://localhost:8000/login                         # 401

# 6.2 — регистрация + Basic Auth с хешированием
curl -X POST http://localhost:8000/register \
     -H "Content-Type: application/json" \
     -d '{"username": "user1", "password": "correctpass"}'
curl -u user1:correctpass http://localhost:8000/login    # 200
curl -u user1:wrongpass   http://localhost:8000/login    # 401

# 6.3 — документация по режиму (запуск с MODE=DEV)
curl -u admin:admin http://localhost:8000/docs           # DEV: 200
curl http://localhost:8000/docs                           # DEV: 401 / PROD: 404
curl http://localhost:8000/redoc                          # всегда 404

# 6.4 — JWT
curl -X POST http://localhost:8000/login \
     -H "Content-Type: application/json" \
     -d '{"username":"john_doe","password":"securepassword123"}'    # -> access_token
curl http://localhost:8000/protected_resource -H "Authorization: Bearer <token>"

# 6.5 — JWT + rate-limit
curl -X POST http://localhost:8000/register \
     -H "Content-Type: application/json" -d '{"username":"alice","password":"qwerty123"}'   # 201
curl -X POST http://localhost:8000/login \
     -H "Content-Type: application/json" -d '{"username":"alice","password":"qwerty123"}'   # 200 + token
# повторный /register в течение минуты -> 429 {"detail":"Too many requests"}

# 7.1 — RBAC
curl -X POST http://localhost:8000/register \
     -H "Content-Type: application/json" -d '{"username":"adm","password":"p","role":"admin"}'
curl -X POST http://localhost:8000/login \
     -H "Content-Type: application/json" -d '{"username":"adm","password":"p"}'             # -> token
curl -X POST http://localhost:8000/resource -H "Authorization: Bearer <token>"             # admin: 200
# guest на POST /resource -> 403

# 8.1 — SQLite register
curl -X POST 'http://127.0.0.1:8000/register' \
     -H 'Content-Type: application/json' -d '{"username": "test_user", "password": "12345"}'

# 8.2 — Todo CRUD
curl -X POST http://127.0.0.1:8000/todos \
     -H 'Content-Type: application/json' -d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}'
curl http://127.0.0.1:8000/todos/1
curl -X PUT http://127.0.0.1:8000/todos/1 \
     -H 'Content-Type: application/json' -d '{"title":"Buy groceries","description":"Milk","completed":true}'
curl -X DELETE http://127.0.0.1:8000/todos/1
```
