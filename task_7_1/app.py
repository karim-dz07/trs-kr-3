"""Задание 7.1.

Управление доступом на основе ролей (RBAC) поверх JWT.

Роли и разрешения:
  * admin — полный CRUD (create/read/update/delete);
  * user  — чтение и обновление (read/update);
  * guest — только чтение (read).

Роль назначается при регистрации и кладётся в JWT (поле "role"). Проверка
роли реализована через зависимость require_roles(...).

Маршруты-демонстрации над ресурсом:
  * POST   /resource — создание  (admin);
  * GET    /resource — чтение    (admin, user, guest);
  * PUT    /resource — обновление(admin, user);
  * DELETE /resource — удаление  (admin);
  * GET    /protected_resource — требует роль admin или user.

Запуск:
    uvicorn app:app --reload
"""

import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext
from pydantic import BaseModel

app = FastAPI()
bearer = HTTPBearer(auto_error=False)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = "dev-secret-key-change-me-in-production-0123456789abcdef0123456789"  # >=32 байт
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

ROLES = {"admin", "user", "guest"}

# username -> {"hashed_password": str, "role": str}
fake_users_db: dict[str, dict] = {}


class RegisterData(BaseModel):
    username: str
    password: str
    role: str = "user"


class LoginData(BaseModel):
    username: str
    password: str


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload


def require_roles(*allowed_roles: str):
    """Фабрика зависимостей: пускает только пользователей с разрешённой ролью."""

    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user.get("role") not in allowed_roles:
            raise HTTPException(status_code=403, detail="Forbidden: insufficient permissions")
        return user

    return checker


@app.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterData):
    if data.role not in ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed: {sorted(ROLES)}")
    if data.username in fake_users_db:
        raise HTTPException(status_code=409, detail="User already exists")
    fake_users_db[data.username] = {
        "hashed_password": pwd_context.hash(data.password),
        "role": data.role,
    }
    return {"message": "New user created", "role": data.role}


@app.post("/login")
def login(data: LoginData):
    user = None
    for username, record in fake_users_db.items():
        if secrets.compare_digest(username, data.username):
            user = record
            break
    if user is None or not pwd_context.verify(data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Authorization failed")
    token = create_access_token({"sub": data.username, "role": user["role"]})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/protected_resource")
def protected_resource(user: dict = Depends(require_roles("admin", "user"))):
    return {"message": "Access granted", "user": user.get("sub"), "role": user.get("role")}


@app.post("/resource")
def create_resource(user: dict = Depends(require_roles("admin"))):
    return {"message": "Resource created", "by": user.get("sub")}


@app.get("/resource")
def read_resource(user: dict = Depends(require_roles("admin", "user", "guest"))):
    return {"message": "Resource read", "by": user.get("sub")}


@app.put("/resource")
def update_resource(user: dict = Depends(require_roles("admin", "user"))):
    return {"message": "Resource updated", "by": user.get("sub")}


@app.delete("/resource")
def delete_resource(user: dict = Depends(require_roles("admin"))):
    return {"message": "Resource deleted", "by": user.get("sub")}
