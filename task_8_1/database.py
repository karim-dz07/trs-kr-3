"""Задание 8.1. Подключение к SQLite и создание таблицы users (raw SQL)."""

import os
import sqlite3

# Путь к файлу БД (можно переопределить переменной окружения DB_PATH).
DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.db"))


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # доступ к колонкам по имени
    return conn


def init_db() -> None:
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    # Запустите один раз, чтобы создать таблицу: python database.py
    init_db()
    print(f"Таблица 'users' готова. БД: {DB_PATH}")
