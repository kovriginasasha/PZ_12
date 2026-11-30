from typing import Optional

from pydantic import BaseModel, field_validator
from sqlmodel import Field, SQLModel


class User(SQLModel, table=True):
    """Таблица user: пользователи системы."""
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    name: str
    password_hash: str          # сам пароль не хранится
    role: str = Field(default="client")  # client / admin


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name is empty")
        return v

    @field_validator("email")
    @classmethod
    def email_looks_valid(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1] or " " in v:
            raise ValueError("email is invalid")
        return v

    @field_validator("password")
    @classmethod
    def password_long_enough(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("password must be at least 6 characters")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {"name": "Анна Петрова", "email": "anna@example.com", "password": "secret123"}
        }
    }


class LoginRequest(BaseModel):
    email: str
    password: str

    model_config = {
        "json_schema_extra": {"example": {"email": "ivan@fitlife.local", "password": "client123"}}
    }


class UserPublic(BaseModel):
    """Что показываем о пользователе (без пароля)."""
    id: int
    email: str
    name: str
    role: str
