"""Задание 6.4.

JWT-аутентификация (PyJWT).

  * POST /login — принимает JSON {username, password}. При верных данных
    генерирует JWT с ограниченным сроком действия и возвращает access_token.
    При неверных — 401 {"detail": "Invalid credentials"}.
  * GET /protected_resource — требует JWT в заголовке Authorization: Bearer.
    Валидный токен → {"message": "Access granted"}; иначе 401.

Запуск:
    uvicorn app:app --reload

Проверка:
    TOKEN=$(curl -s -X POST http://localhost:8000/login \
        -H "Content-Type: application/json" \
        -d '{"username":"john_doe","password":"securepassword123"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
    curl http://localhost:8000/protected_resource -H "Authorization: Bearer $TOKEN"
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

app = FastAPI()
bearer = HTTPBearer(auto_error=False)

SECRET_KEY = "dev-secret-key-change-me-in-production-0123456789abcdef0123456789"  # >=32 байт; в проде — из секретного хранилища
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Демо-база (для 6.4 пароли в открытом виде; хеширование — в 6.5).
fake_users = {"john_doe": "securepassword123"}


class LoginData(BaseModel):
    username: str
    password: str


def authenticate_user(username: str, password: str) -> bool:
    return fake_users.get(username) == password


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        return jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


@app.post("/login")
def login(data: LoginData):
    if not authenticate_user(data.username, data.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token({"sub": data.username})
    return {"access_token": token}


@app.get("/protected_resource")
def protected_resource(payload: dict = Depends(verify_token)):
    return {"message": "Access granted", "user": payload.get("sub")}
