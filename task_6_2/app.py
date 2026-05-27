"""Задание 6.2.

Безопасная аутентификация: хеширование паролей (passlib + bcrypt) и защита
от тайминг-атак (secrets.compare_digest + всегда выполняемая проверка хеша).

  * POST /register — принимает User (username, password), хеширует пароль,
    сохраняет UserInDB в fake_users_db (открытый пароль не хранится).
  * GET /login — Basic-аутентификация через зависимость auth_user; при успехе
    возвращает {"message": "Welcome, <username>!"}, иначе 401 + WWW-Authenticate.

Запуск:
    uvicorn app:app --reload

Проверка:
    curl -X POST http://localhost:8000/register \
         -H "Content-Type: application/json" \
         -d '{"username": "user1", "password": "correctpass"}'
    curl -u user1:correctpass http://localhost:8000/login   # 200
    curl -u user1:wrongpass   http://localhost:8000/login   # 401
"""

import secrets

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from passlib.context import CryptContext

from models import User, UserInDB

app = FastAPI()
security = HTTPBasic()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory "база" пользователей: username -> UserInDB.
fake_users_db: dict[str, UserInDB] = {}

# Фиктивный хеш для проверки даже несуществующего пользователя — чтобы время
# ответа не зависело от того, существует ли логин (защита от тайминг-атак).
_DUMMY_HASH = pwd_context.hash("dummy-password-to-equalize-timing")


def auth_user(credentials: HTTPBasicCredentials = Depends(security)) -> UserInDB:
    user = fake_users_db.get(credentials.username)
    hashed = user.hashed_password if user is not None else _DUMMY_HASH
    password_ok = pwd_context.verify(credentials.password, hashed)
    username_ok = user is not None and secrets.compare_digest(credentials.username, user.username)
    if not (user is not None and username_ok and password_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    return user


@app.post("/register")
def register(user: User):
    hashed = pwd_context.hash(user.password)
    fake_users_db[user.username] = UserInDB(username=user.username, hashed_password=hashed)
    return {"message": f"User '{user.username}' registered successfully"}


@app.get("/login")
def login(user: UserInDB = Depends(auth_user)):
    return {"message": f"Welcome, {user.username}!"}
