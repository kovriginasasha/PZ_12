# FitLife — ЛР №3: подключение базы данных (SQLite + SQLModel)

Те же два сервиса и те же действия, что в ЛР №2, но данные хранятся в БД и не пропадают
при перезапуске. У каждого сервиса своя база (микросервисный подход):

| Сервис | Порт | Файл БД | Таблицы |
|---|---|---|---|
| subscriptions_service | 8001 | subscriptions.db | tariff, subscription, payment |
| booking_service | 8002 | booking.db | fitclass, booking |
| auth_service | 8003 | auth.db | user |

Файлы .db создаются автоматически при первом запуске: функция conn() (database/connection.py)
вызывается при старте приложения и выполняет SQLModel.metadata.create_all(engine).
echo=True: в терминале видны SQL-команды (CREATE TABLE, INSERT, SELECT).

CRUD-операции: тарифы (сервис 8001) и занятия (сервис 8002) — create/read/update/delete.
Готовые команды curl: COMMANDS.md (два набора).

    python3 -m venv venv && source venv/bin/activate
    pip install -r requirements.txt

Терминал 1:  cd subscriptions_service && python3 main.py
Терминал 2:  cd booking_service && python3 main.py
Терминал 3:  cd auth_service && python3 main.py

Swagger: http://127.0.0.1:8001/docs  и  http://127.0.0.1:8002/docs
Номер клиента (client_id) указывается в теле запроса или параметром адреса; в Swagger уже подставлен 1.

## Вход и права доступа
Добавлен третий сервис, auth_service (порт 8003, база auth.db, таблица user): регистрация, вход, выдача токена (JWT).
Токен подписан секретным ключом, одинаковым у всех трёх сервисов (auth_utils.py, переменная FITLIFE_SECRET).
Номер клиента теперь берётся из токена, а не из запроса: оформить абонемент или записаться за другого человека нельзя.

| Действие | Кто может |
|---|---|
| Посмотреть тарифы и расписание | все, без входа |
| Купить абонемент, записаться, свои записи и абонементы | любой вошедший |
| Создать / изменить / удалить тариф или занятие, закрыть просроченные абонементы | только администратор |

Демо-пользователи (создаются при первом запуске): администратор admin@fitlife.local / admin123,
клиент ivan@fitlife.local / client123 (у него просроченный абонемент для демонстрации).
Новые пользователи через регистрацию всегда получают роль client.

## Проверка
1. Войти как ivan@fitlife.local, :8002 POST /bookings/ {"class_id":1} -> 403 (нет действующего абонемента)
2. :8001 POST /subscriptions/buy {"tariff_id":1,"card_token":"declined"} -> 402
3. :8001 POST /subscriptions/buy {"tariff_id":1,"card_token":"tok_visa_4242"} -> 201
4. :8002 POST /bookings/ {"class_id":1} -> 201
5. Остановить оба сервиса и запустить снова: GET /bookings/my и GET /subscriptions/my показывают данные (они в БД).
6. Под клиентом POST /tariffs/new -> 403 (нужны права администратора); без токена POST /bookings/ -> 401.
7. Под администратором POST /subscriptions/expire переводит просроченный абонемент Ивана в expired.

В Swagger: сначала POST /auth/login, скопировать access_token, нажать Authorize и вставить токен.

## Просмотр базы
    cd subscriptions_service
    sqlite3 subscriptions.db
    .tables
    SELECT * FROM subscription;
    SELECT * FROM payment;
    .quit

Сброс данных: остановить сервис, удалить файл .db, запустить снова.

## Пользовательский интерфейс (frontend/index.html)
Одна страница на HTML + JavaScript, без установки пакетов. Работает поверх трёх сервисов.
Сначала экран входа и регистрации; после входа показываются вкладки. Вкладка «Управление» есть только у администратора.

    Терминал 4:  cd frontend && python3 -m http.server 8000
    Браузер:     http://127.0.0.1:8000

Вкладки: «Абонемент» (тарифы, покупка, история), «Расписание» (запись на занятие),
«Мои записи», «Управление» (тарифы и занятия: создание, изменение, удаление).


## Запуск через Docker

См. `DOCKER.md`. Для запуска всех компонентов используйте `docker compose up --build`.
