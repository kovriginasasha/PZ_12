"""База сервиса входа: файл auth.db (SQLite через SQLModel)."""
import os
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine, select

from models.users import User
from security import hash_password

DB_FILE = Path(__file__).resolve().parent.parent / "auth.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DB_FILE}")

engine = create_engine(DATABASE_URL, echo=True, connect_args={"check_same_thread": False})


def get_session():
    with Session(engine) as session:
        yield session


def conn() -> None:
    """Создаёт таблицу и при первом запуске добавляет двух демо-пользователей."""
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if session.exec(select(User)).first() is not None:
            return
        # id 1 - администратор, id 2 - обычный клиент (порядок важен для демо-данных абонементов)
        session.add_all([
            User(email="admin@fitlife.local", name="Администратор",
                 password_hash=hash_password("admin123"), role="admin"),
            User(email="ivan@fitlife.local", name="Иван Клиентов",
                 password_hash=hash_password("client123"), role="client"),
        ])
        session.commit()
