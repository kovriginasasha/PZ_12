"""API-тесты FitLife. Используют отдельные временные SQLite-базы.

Каждая проверка вынесена в отдельный тест и помечена в имени:
  *_positive_*  - так делать можно, операция должна пройти;
  *_negative_*  - так делать нельзя, система должна отказать с понятным кодом.
Запуск только положительных:  python3 -m pytest -v -m positive
Запуск только отрицательных:  python3 -m pytest -v -m negative
"""
import importlib
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine

positive = pytest.mark.positive
negative = pytest.mark.negative

SERVICE_DIRS = {
    "auth": "auth_service",
    "booking": "booking_service",
    "subscriptions": "subscriptions_service",
}
MODULES = [
    "main", "database", "database.connection", "models", "models.users",
    "models.classes", "models.bookings", "models.tariffs", "models.subscriptions",
    "routes", "routes.auth", "routes.classes", "routes.bookings",
    "routes.tariffs", "routes.subscriptions", "security", "auth_utils",
    "services", "services.payment_gateway", "services.subscriptions_client",
]


@pytest.fixture
def app_factory(tmp_path):
    added_paths = []

    def build(service):
        # В каждом сервисе есть модули с одинаковыми именами, поэтому импортируем
        # приложение изолированно и очищаем кэш импортов перед следующим сервисом.
        for name in MODULES:
            sys.modules.pop(name, None)
        SQLModel.metadata.clear()
        service_path = str(Path(__file__).resolve().parents[1] / SERVICE_DIRS[service])
        sys.path.insert(0, service_path)
        added_paths.append(service_path)

        main = importlib.import_module("main")
        connection = importlib.import_module("database.connection")
        engine = create_engine(
            f"sqlite:///{tmp_path / (service + '_tests.db')}",
            connect_args={"check_same_thread": False},
        )
        SQLModel.metadata.create_all(engine)

        def override_session():
            with Session(engine) as session:
                yield session

        main.app.dependency_overrides[connection.get_session] = override_session
        # TestClient без контекстного менеджера не запускает lifespan с conn(),
        # поэтому реальные файлы БД приложения не затрагиваются.
        return TestClient(main.app), engine

    yield build
    for name in MODULES:
        sys.modules.pop(name, None)
    SQLModel.metadata.clear()
    for path in added_paths:
        while path in sys.path:
            sys.path.remove(path)


def auth_headers(service, role="client", user_id=100, hours=1):
    """Заголовок с токеном. hours < 0 даёт уже просроченный токен."""
    auth_utils = importlib.import_module("auth_utils")
    payload = {
        "sub": str(user_id), "name": "Тестовый пользователь", "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=hours),
    }
    token = jwt.encode(payload, auth_utils.SECRET_KEY, algorithm=auth_utils.ALGORITHM)
    return {"Authorization": f"Bearer {token}"}


# ======================================================================
# AUTH SERVICE: регистрация
# ======================================================================

def register(client, email="anna@example.com", name="Анна Петрова", password="secret123"):
    return client.post("/auth/register", json={
        "name": name, "email": email, "password": password,
    })


@positive
def test_registration_positive_new_email_is_accepted(app_factory):
    """Новая почта: регистрация проходит."""
    client, _ = app_factory("auth")
    response = register(client, "anna@example.com")
    assert response.status_code == 201
    assert response.json()["message"] == "User registered successfully"


@positive
def test_registration_positive_two_different_emails_are_accepted(app_factory):
    """Две разные почты: оба пользователя регистрируются."""
    client, _ = app_factory("auth")
    assert register(client, "anna@example.com").status_code == 201
    assert register(client, "boris@example.com").status_code == 201


@negative
def test_registration_negative_same_email_twice_is_rejected(app_factory):
    """Одна и та же почта: в первый раз можно, во второй раз нельзя."""
    client, _ = app_factory("auth")
    first = register(client, "anna@example.com")
    second = register(client, "anna@example.com")
    assert first.status_code == 201   # первый раз успешно
    assert second.status_code == 409  # второй раз отказ: почта уже занята


@negative
def test_registration_negative_same_email_in_other_case_is_rejected(app_factory):
    """Та же почта, но заглавными буквами, считается занятой."""
    client, _ = app_factory("auth")
    assert register(client, "anna@example.com").status_code == 201
    assert register(client, "ANNA@example.com").status_code == 409


@negative
def test_registration_negative_empty_name_is_rejected(app_factory):
    """Имя из одного пробела не принимается."""
    client, _ = app_factory("auth")
    assert register(client, name=" ").status_code == 422


@negative
def test_registration_negative_email_without_at_sign_is_rejected(app_factory):
    """Почта без знака @ не принимается."""
    client, _ = app_factory("auth")
    assert register(client, email="bad-email").status_code == 422


@negative
def test_registration_negative_short_password_is_rejected(app_factory):
    """Пароль из 3 символов не принимается (нужно не меньше 6)."""
    client, _ = app_factory("auth")
    assert register(client, password="123").status_code == 422


# ======================================================================
# AUTH SERVICE: вход и профиль
# ======================================================================

@positive
def test_login_positive_correct_password_returns_token(app_factory):
    """Верные почта и пароль: выдаётся токен и данные пользователя."""
    client, _ = app_factory("auth")
    register(client, "anna@example.com", password="secret123")
    login = client.post("/auth/login", json={
        "email": "anna@example.com", "password": "secret123",
    })
    assert login.status_code == 200
    assert login.json()["access_token"]
    assert login.json()["user"]["email"] == "anna@example.com"


@positive
def test_login_positive_email_in_other_case_is_accepted(app_factory):
    """Почта, набранная заглавными буквами, всё равно подходит."""
    client, _ = app_factory("auth")
    register(client, "anna@example.com", password="secret123")
    login = client.post("/auth/login", json={
        "email": "ANNA@example.com", "password": "secret123",
    })
    assert login.status_code == 200


@negative
def test_login_negative_wrong_password_is_rejected(app_factory):
    """Почта верная, пароль неверный: вход запрещён."""
    client, _ = app_factory("auth")
    register(client, "anna@example.com", password="secret123")
    login = client.post("/auth/login", json={
        "email": "anna@example.com", "password": "wrongpass",
    })
    assert login.status_code == 401


@negative
def test_login_negative_unknown_email_is_rejected(app_factory):
    """Такой почты в системе нет: вход запрещён."""
    client, _ = app_factory("auth")
    login = client.post("/auth/login", json={
        "email": "nobody@example.com", "password": "secret123",
    })
    assert login.status_code == 401


@positive
def test_profile_positive_with_token_returns_user_without_password(app_factory):
    """С токеном профиль открывается, хеша пароля в ответе нет."""
    client, _ = app_factory("auth")
    register(client, "anna@example.com", password="secret123")
    token = client.post("/auth/login", json={
        "email": "anna@example.com", "password": "secret123",
    }).json()["access_token"]
    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["email"] == "anna@example.com"
    assert "password_hash" not in profile.json()


@negative
def test_profile_negative_without_token_is_rejected(app_factory):
    """Без токена профиль не открывается."""
    client, _ = app_factory("auth")
    assert client.get("/auth/me").status_code == 401


@negative
def test_profile_negative_garbage_token_is_rejected(app_factory):
    """Выдуманная строка вместо токена не принимается."""
    client, _ = app_factory("auth")
    profile = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert profile.status_code == 401


@negative
def test_profile_negative_expired_token_is_rejected(app_factory):
    """Токен с истёкшим сроком действия не принимается."""
    client, _ = app_factory("auth")
    expired = auth_headers("auth", hours=-1)
    assert client.get("/auth/me", headers=expired).status_code == 401


# ======================================================================
# SUBSCRIPTIONS SERVICE: тарифы
# ======================================================================

def add_tariff(engine):
    model = importlib.import_module("models.tariffs").Tariff
    with Session(engine) as session:
        tariff = model(name="Месяц", price=2500, duration_days=30)
        session.add(tariff)
        session.commit()
        session.refresh(tariff)
        return tariff.id


@positive
def test_tariff_list_positive_sorted_by_price(app_factory):
    """Тарифы приходят от дешёвого к дорогому, даже если добавлены наоборот."""
    client, engine = app_factory("subscriptions")
    model = importlib.import_module("models.tariffs").Tariff
    with Session(engine) as session:
        session.add_all([
            model(name="Год", price=21000, duration_days=365),
            model(name="Месяц", price=2500, duration_days=30),
        ])
        session.commit()
    response = client.get("/tariffs/")
    assert response.status_code == 200
    assert [item["price"] for item in response.json()] == [2500, 21000]


@positive
def test_tariff_get_positive_existing_id_returns_tariff(app_factory):
    """Существующий тариф находится по номеру."""
    client, engine = app_factory("subscriptions")
    tariff_id = add_tariff(engine)
    response = client.get(f"/tariffs/{tariff_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Месяц"


@negative
def test_tariff_get_negative_unknown_id_returns_not_found(app_factory):
    """Тарифа с номером 999 нет: ответ 404."""
    client, _ = app_factory("subscriptions")
    assert client.get("/tariffs/999").status_code == 404


@positive
def test_tariff_creation_positive_admin_can_create(app_factory):
    """Администратор создаёт тариф, и тариф появляется в списке."""
    client, _ = app_factory("subscriptions")
    data = {"name": "Новый тариф", "price": 3000, "duration_days": 30}
    created = client.post("/tariffs/new", json=data,
                          headers=auth_headers("subscriptions", role="admin", user_id=1))
    assert created.status_code == 201
    names = [item["name"] for item in client.get("/tariffs/").json()]
    assert names == ["Новый тариф"]


@negative
def test_tariff_creation_negative_client_is_forbidden(app_factory):
    """Клиент не может создать тариф, и в списке ничего не появляется."""
    client, _ = app_factory("subscriptions")
    data = {"name": "Новый тариф", "price": 3000, "duration_days": 30}
    denied = client.post("/tariffs/new", json=data, headers=auth_headers("subscriptions"))
    assert denied.status_code == 403
    assert client.get("/tariffs/").json() == []


@negative
def test_tariff_creation_negative_without_token_is_rejected(app_factory):
    """Без токена тариф создать нельзя."""
    client, _ = app_factory("subscriptions")
    data = {"name": "Новый тариф", "price": 3000, "duration_days": 30}
    assert client.post("/tariffs/new", json=data).status_code == 401


# ======================================================================
# SUBSCRIPTIONS SERVICE: покупка абонемента
# ======================================================================

@positive
def test_subscription_purchase_positive_valid_card_activates_subscription(app_factory):
    """Карта в порядке: оплата проходит, в истории появляется активный абонемент."""
    client, engine = app_factory("subscriptions")
    tariff_id = add_tariff(engine)
    headers = auth_headers("subscriptions")
    buy = client.post("/subscriptions/buy",
                      json={"tariff_id": tariff_id, "card_token": "tok_visa_4242"},
                      headers=headers)
    assert buy.status_code == 201
    history = client.get("/subscriptions/my", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["status"] == "active"


@negative
def test_subscription_purchase_negative_declined_card_creates_nothing(app_factory):
    """Банк отказал в оплате: ответ 402, абонемент не создаётся."""
    client, engine = app_factory("subscriptions")
    tariff_id = add_tariff(engine)
    headers = auth_headers("subscriptions")
    buy = client.post("/subscriptions/buy",
                      json={"tariff_id": tariff_id, "card_token": "declined"},
                      headers=headers)
    assert buy.status_code == 402
    assert client.get("/subscriptions/my", headers=headers).json() == []


@negative
def test_subscription_purchase_negative_unknown_tariff_returns_not_found(app_factory):
    """Тарифа 999 нет: ответ 404."""
    client, _ = app_factory("subscriptions")
    buy = client.post("/subscriptions/buy",
                      json={"tariff_id": 999, "card_token": "tok_visa_4242"},
                      headers=auth_headers("subscriptions"))
    assert buy.status_code == 404


@negative
def test_subscription_purchase_negative_without_token_is_rejected(app_factory):
    """Без токена купить абонемент нельзя."""
    client, _ = app_factory("subscriptions")
    buy = client.post("/subscriptions/buy",
                      json={"tariff_id": 1, "card_token": "tok_visa_4242"})
    assert buy.status_code == 401


# ======================================================================
# BOOKING SERVICE: расписание и создание занятий
# ======================================================================

def add_class(engine, capacity=5):
    model = importlib.import_module("models.classes").FitClass
    with Session(engine) as session:
        item = model(title="Тестовая тренировка", trainer="Тестовый тренер",
                     starts_at=datetime.now() + timedelta(days=2), capacity=capacity)
        session.add(item)
        session.commit()
        session.refresh(item)
        return item.id


@positive
def test_class_schedule_positive_shows_free_places(app_factory):
    """В расписании у занятия на 5 мест свободно 5, пока никто не записался."""
    client, engine = app_factory("booking")
    add_class(engine, capacity=5)
    response = client.get("/classes/")
    assert response.status_code == 200
    assert response.json()[0]["title"] == "Тестовая тренировка"
    assert response.json()[0]["free_places"] == 5


@positive
def test_class_creation_positive_admin_can_create(app_factory):
    """Администратор создаёт занятие, и оно появляется в расписании."""
    client, _ = app_factory("booking")
    data = {"title": "Пилатес", "trainer": "Орлова Е.",
            "starts_at": (datetime.now() + timedelta(days=3)).isoformat(), "capacity": 12}
    created = client.post("/classes/new", json=data,
                          headers=auth_headers("booking", role="admin", user_id=1))
    assert created.status_code == 201
    titles = [item["title"] for item in client.get("/classes/").json()]
    assert titles == ["Пилатес"]


@negative
def test_class_creation_negative_client_is_forbidden(app_factory):
    """Клиент не может создать занятие, и расписание остаётся пустым."""
    client, _ = app_factory("booking")
    data = {"title": "Пилатес", "trainer": "Орлова Е.",
            "starts_at": (datetime.now() + timedelta(days=3)).isoformat(), "capacity": 12}
    denied = client.post("/classes/new", json=data, headers=auth_headers("booking"))
    assert denied.status_code == 403
    assert client.get("/classes/").json() == []


# ======================================================================
# BOOKING SERVICE: запись на занятие
# (ответ сервиса абонементов подменяется через monkeypatch)
# ======================================================================

@positive
def test_booking_positive_with_subscription_creates_booking(app_factory, monkeypatch):
    """Абонемент есть: запись проходит, свободных мест становится на одно меньше."""
    client, engine = app_factory("booking")
    class_id = add_class(engine, capacity=5)
    route = importlib.import_module("routes.bookings")
    monkeypatch.setattr(route, "has_active_subscription", lambda token, on_date: True)
    headers = auth_headers("booking")
    response = client.post("/bookings/", json={"class_id": class_id}, headers=headers)
    assert response.status_code == 201
    assert len(client.get("/bookings/my", headers=headers).json()) == 1
    assert client.get("/classes/").json()[0]["free_places"] == 4


@negative
def test_booking_negative_without_subscription_is_forbidden(app_factory, monkeypatch):
    """Абонемента нет: запись запрещена, свободные места не уменьшаются."""
    client, engine = app_factory("booking")
    class_id = add_class(engine, capacity=5)
    route = importlib.import_module("routes.bookings")
    monkeypatch.setattr(route, "has_active_subscription", lambda token, on_date: False)
    headers = auth_headers("booking")
    response = client.post("/bookings/", json={"class_id": class_id}, headers=headers)
    assert response.status_code == 403
    assert client.get("/classes/").json()[0]["free_places"] == 5


@negative
def test_booking_negative_same_class_twice_is_rejected(app_factory, monkeypatch):
    """На одно занятие один клиент записывается один раз: повторная запись отклоняется."""
    client, engine = app_factory("booking")
    class_id = add_class(engine)
    route = importlib.import_module("routes.bookings")
    monkeypatch.setattr(route, "has_active_subscription", lambda token, on_date: True)
    headers = auth_headers("booking")
    first = client.post("/bookings/", json={"class_id": class_id}, headers=headers)
    second = client.post("/bookings/", json={"class_id": class_id}, headers=headers)
    assert first.status_code == 201   # первая запись успешна
    assert second.status_code == 409  # вторая запись на то же занятие отклонена


@negative
def test_booking_negative_full_class_is_rejected(app_factory, monkeypatch):
    """На занятии 1 место, оно уже занято другим клиентом: запись отклоняется."""
    client, engine = app_factory("booking")
    class_id = add_class(engine, capacity=1)
    model = importlib.import_module("models.bookings").Booking
    with Session(engine) as session:
        session.add(model(class_id=class_id, client_id=999, status="active",
                          created_at=datetime.now()))
        session.commit()
    route = importlib.import_module("routes.bookings")
    monkeypatch.setattr(route, "has_active_subscription", lambda token, on_date: True)
    response = client.post("/bookings/", json={"class_id": class_id},
                           headers=auth_headers("booking"))
    assert response.status_code == 409


@negative
def test_booking_negative_unknown_class_returns_not_found(app_factory):
    """Занятия 999 нет: ответ 404."""
    client, _ = app_factory("booking")
    response = client.post("/bookings/", json={"class_id": 999},
                           headers=auth_headers("booking"))
    assert response.status_code == 404


@negative
def test_booking_negative_without_token_is_rejected(app_factory):
    """Без токена записаться нельзя."""
    client, _ = app_factory("booking")
    assert client.post("/bookings/", json={"class_id": 1}).status_code == 401
