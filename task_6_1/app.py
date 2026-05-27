"""Задание 6.1.

Защищённая Basic-аутентификацией конечная точка GET /login. Проверка
учётных данных вынесена в зависимость (Depends). При неверных или
отсутствующих данных — 401 с заголовком WWW-Authenticate: Basic (браузер
снова покажет окно ввода логина/пароля). При успехе — секретное сообщение.

Запуск:
    uvicorn app:app --reload

Проверка:
    curl -u admin:secret http://localhost:8000/login   # 200 + секрет
    curl -u admin:wrong  http://localhost:8000/login    # 401
    curl http://localhost:8000/login                     # 401
"""

import secrets

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()
security = HTTPBasic()

USERNAME = "admin"
PASSWORD = "secret"


def check_credentials(credentials: HTTPBasicCredentials = Depends(security)) -> str:
    # secrets.compare_digest — сравнение за постоянное время (защита от тайминг-атак).
    correct_username = secrets.compare_digest(credentials.username, USERNAME)
    correct_password = secrets.compare_digest(credentials.password, PASSWORD)
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


@app.get("/login")
def login(username: str = Depends(check_credentials)):
    return {"message": "You got my secret, welcome"}
