"""Проверка токена (JWT), который выдал сервис входа (порт 8003).
Секретный ключ должен быть одинаковым у всех трёх сервисов: так сервисы
доверяют токену и не обращаются в сервис входа при каждом запросе."""
import os
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

SECRET_KEY = os.getenv("FITLIFE_SECRET", "fitlife-dev-secret-change-me")
ALGORITHM = "HS256"

# HTTPBearer добавляет в Swagger кнопку Authorize, куда вставляется токен
bearer = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: int
    name: str
    role: str   # "client" или "admin"
    token: str  # нужен, чтобы передать его в другой сервис


def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> CurrentUser:
    """Достаёт пользователя из заголовка Authorization: Bearer <токен>."""
    if creds is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return CurrentUser(
            id=int(payload["sub"]),
            name=payload.get("name", ""),
            role=payload.get("role", "client"),
            token=creds.credentials,
        )
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    """Пропускает только администратора."""
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin rights required",
        )
    return user
