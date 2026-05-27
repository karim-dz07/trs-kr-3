"""Задание 6.2. Модели пользователя (наследование, DRY)."""

from pydantic import BaseModel


class UserBase(BaseModel):
    username: str


class User(UserBase):
    """Модель входных данных — содержит открытый пароль."""

    password: str


class UserInDB(UserBase):
    """Модель для хранения в БД — только хеш пароля, без открытого пароля."""

    hashed_password: str
