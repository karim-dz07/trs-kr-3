"""Задание 8.1.

POST /register сохраняет username и password в таблицу users (SQLite, raw SQL).
Пароль хранится в открытом виде (по условию задания).

Запуск:
    python database.py          # один раз — создать таблицу
    uvicorn main:app --reload

Проверка:
    curl -X POST 'http://127.0.0.1:8000/register' \
         -H 'Content-Type: application/json' \
         -d '{"username": "test_user", "password": "12345"}'
"""

from fastapi import FastAPI
from pydantic import BaseModel

from database import get_db_connection, init_db

app = FastAPI()

# Гарантируем наличие таблицы при старте (IF NOT EXISTS — безопасно).
init_db()


class User(BaseModel):
    username: str
    password: str


@app.post("/register")
def register(user: User):
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        (user.username, user.password),
    )
    conn.commit()
    conn.close()
    return {"message": "User registered successfully!"}
