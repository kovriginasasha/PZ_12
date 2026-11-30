from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from auth_utils import CurrentUser, get_current_user
from database.connection import get_session
from models.users import LoginRequest, RegisterRequest, User, UserPublic
from security import create_token, hash_password, verify_password

auth_router = APIRouter(tags=["Auth"])


def to_public(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "role": u.role}


@auth_router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, session: Session = Depends(get_session)) -> dict:
    """Регистрация: всегда создаёт клиента (роль admin через API получить нельзя)."""
    exists = session.exec(select(User).where(User.email == data.email)).first()
    if exists is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )
    user = User(email=data.email, name=data.name,
                password_hash=hash_password(data.password), role="client")
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"message": "User registered successfully", "id": user.id}


@auth_router.post("/login")
def login(data: LoginRequest, session: Session = Depends(get_session)) -> dict:
    """Вход: проверяем почту и пароль, выдаём токен."""
    user = session.exec(select(User).where(User.email == data.email.strip().lower())).first()
    # одно и то же сообщение для "нет такой почты" и "неверный пароль",
    # чтобы нельзя было узнать, какие почты зарегистрированы
    if user is None or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    return {
        "access_token": create_token(user.id, user.name, user.role),
        "token_type": "bearer",
        "user": to_public(user),
    }


@auth_router.get("/me", response_model=UserPublic)
def me(current: CurrentUser = Depends(get_current_user),
       session: Session = Depends(get_session)) -> dict:
    """Кто сейчас вошёл (по токену)."""
    user = session.get(User, current.id)
    if user is None:  # токен выдан, но пользователя уже нет
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return to_public(user)
