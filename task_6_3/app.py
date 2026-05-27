"""Задание 6.3.

Управление документацией в зависимости от режима окружения MODE (DEV/PROD).

  * DEV : /docs и /openapi.json защищены Basic-аутентификацией (логин/пароль
          из DOCS_USER/DOCS_PASSWORD); /redoc скрыт; служебные маршруты
          исключены из схемы (include_in_schema=False).
  * PROD: /docs, /openapi.json и /redoc полностью отключены → 404.
  * Недопустимое значение MODE → приложение не стартует (RuntimeError).

Переменные окружения берутся из .env (см. .env.example). Файл .env НЕ
коммитится (он в .gitignore).

Запуск:
    MODE=DEV uvicorn app:app --reload      # или задать MODE в .env

Проверка:
    curl -u admin:admin http://localhost:8000/docs     # DEV: 200
    curl http://localhost:8000/docs                     # DEV: 401 / PROD: 404
"""

import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPBasic, HTTPBasicCredentials

load_dotenv()

MODE = os.getenv("MODE", "DEV").upper()
DOCS_USER = os.getenv("DOCS_USER", "admin")
DOCS_PASSWORD = os.getenv("DOCS_PASSWORD", "admin")

if MODE not in {"DEV", "PROD"}:
    raise RuntimeError(f"Недопустимое значение MODE={MODE!r}. Разрешены: DEV, PROD.")

# Отключаем стандартные маршруты документации — в DEV добавим свои, защищённые.
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
security = HTTPBasic()


def verify_docs_access(credentials: HTTPBasicCredentials = Depends(security)) -> bool:
    user_ok = secrets.compare_digest(credentials.username, DOCS_USER)
    pass_ok = secrets.compare_digest(credentials.password, DOCS_PASSWORD)
    if not (user_ok and pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )
    return True


if MODE == "DEV":

    @app.get("/openapi.json", include_in_schema=False)
    def protected_openapi(_: bool = Depends(verify_docs_access)):
        return get_openapi(title=app.title, version=app.version, routes=app.routes)

    @app.get("/docs", include_in_schema=False)
    def protected_docs(_: bool = Depends(verify_docs_access)):
        return get_swagger_ui_html(openapi_url="/openapi.json", title=f"{app.title} — docs")


@app.get("/")
def root():
    return {"mode": MODE, "message": "API is running"}
