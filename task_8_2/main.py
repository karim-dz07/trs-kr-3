"""Задание 8.2.

CRUD-операции над ресурсом Todo в SQLite (raw SQL):
  * POST   /todos        — создать (title, description) → 201, completed=False;
  * GET    /todos/{id}   — получить (404, если нет);
  * PUT    /todos/{id}   — обновить (title, description, completed);
  * DELETE /todos/{id}   — удалить (404, если нет).

Запуск:
    python database.py          # один раз — создать таблицу
    uvicorn main:app --reload

Проверка:
    curl -X POST http://127.0.0.1:8000/todos \
         -H 'Content-Type: application/json' \
         -d '{"title": "Buy groceries", "description": "Milk, eggs, bread"}'
    curl http://127.0.0.1:8000/todos/1
"""

import sqlite3

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from database import get_db_connection, init_db

app = FastAPI()
init_db()


class TodoCreate(BaseModel):
    title: str
    description: str | None = None


class TodoUpdate(BaseModel):
    title: str
    description: str | None = None
    completed: bool


def serialize(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"]),
    }


def fetch_todo(conn: sqlite3.Connection, todo_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()


@app.post("/todos", status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate):
    conn = get_db_connection()
    cursor = conn.execute(
        "INSERT INTO todos (title, description, completed) VALUES (?, ?, 0)",
        (todo.title, todo.description),
    )
    conn.commit()
    row = fetch_todo(conn, cursor.lastrowid)
    conn.close()
    return serialize(row)


@app.get("/todos/{todo_id}")
def read_todo(todo_id: int):
    conn = get_db_connection()
    row = fetch_todo(conn, todo_id)
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return serialize(row)


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoUpdate):
    conn = get_db_connection()
    if fetch_todo(conn, todo_id) is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")
    conn.execute(
        "UPDATE todos SET title = ?, description = ?, completed = ? WHERE id = ?",
        (todo.title, todo.description, int(todo.completed), todo_id),
    )
    conn.commit()
    row = fetch_todo(conn, todo_id)
    conn.close()
    return serialize(row)


@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    conn = get_db_connection()
    if fetch_todo(conn, todo_id) is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Todo not found")
    conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return {"message": "Todo deleted successfully"}
