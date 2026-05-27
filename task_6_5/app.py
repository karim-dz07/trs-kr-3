"""Задание 6.5.

JWT-аутентификация с регистрацией, хешированием паролей (passlib/bcrypt) и
ограничением частоты запросов (slowapi).

  * POST /register — 409 если пользователь существует, иначе 201 и
    {"message": "New user created"}. Лимит: 1 запрос/мин.
  * POST /login — 404 если пользователя нет; 401 при неверном пароле;
    при успехе — JWT {"sub": username} в access_token. Лимит: 5 запросов/мин.
  * GET /protected_resource — требует Bearer-токен.
  * Превышение лимита → 429 {"detail": "Too many requests"}.

Поиск username в БД выполняется через secrets.compare_digest (анти-тайминг).

Запуск:
    uvicorn app:app --reload
"""

import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

SECRET_KEY = "dev-secret-key-change-me-in-production-0123456789abcdef0123456789"  # >=32 байт
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter

bearer = HTTPBearer(auto_error=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# username -> hashed_password
fake_users_db: dict[str, str] = {}


class Credentials(BaseModel):
    username: str
    password: str


def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(status_code=429, content={"detail": "Too many requests"})


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)


def find_user(username: str) -> tuple[str, str] | None:
    """Поиск пользователя со сравнением username за постоянное время."""
    for stored_username, hashed in fake_users_db.items():
        if secrets.compare_digest(stored_username, username):
            return stored_username, hashed
    return None


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


@app.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit("1/minute")
def register(request: Request, user: Credentials):
    if find_user(user.username) is not None:
        raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[user.username] = pwd_context.hash(user.password)
    return {"message": "New user created"}


@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, user: Credentials):
    found = find_user(user.username)
    if found is None:
        raise HTTPException(status_code=404, detail="User not found")
    _, hashed = found
    if not pwd_context.verify(user.password, hashed):
        raise HTTPException(status_code=401, detail="Authorization failed")
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/protected_resource")
def protected_resource(payload: dict = Depends(verify_token)):
    return {"message": "Access granted", "user": payload.get("sub")}
