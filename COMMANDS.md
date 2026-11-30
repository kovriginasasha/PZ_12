# Команды для работы с записями в БД (ЛР №3, с входом)

Сервисы должны быть запущены (порты 8001, 8002, 8003). Сначала получаем токен и кладём его в переменную.

    # вход администратора (для тарифов и занятий) - токен в переменную TOKEN
    TOKEN=$(curl -s -X POST 'http://127.0.0.1:8003/auth/login' -H 'Content-Type: application/json' \
      -d '{"email":"admin@fitlife.local","password":"admin123"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

    # регистрация нового клиента
    curl -X POST 'http://127.0.0.1:8003/auth/register' -H 'Content-Type: application/json' \
      -d '{"name":"Анна Петрова","email":"anna@example.com","password":"secret123"}'

    # кто вошёл
    curl 'http://127.0.0.1:8003/auth/me' -H "Authorization: Bearer $TOKEN"

## Набор 1. Тарифы (сервис 8001, БД subscriptions.db), создание/изменение/удаление только у администратора

    curl 'http://127.0.0.1:8001/tariffs/'
    curl 'http://127.0.0.1:8001/tariffs/1'
    curl -X POST 'http://127.0.0.1:8001/tariffs/new' -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"name":"Полугодие","price":12000,"duration_days":180}'
    curl -X PUT 'http://127.0.0.1:8001/tariffs/edit/4' -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"price":11500}'
    curl -X DELETE 'http://127.0.0.1:8001/tariffs/delete/4' -H "Authorization: Bearer $TOKEN"
    # тариф 1 удалить нельзя (409): по нему оформлены абонементы
    curl -X DELETE 'http://127.0.0.1:8001/tariffs/delete/1' -H "Authorization: Bearer $TOKEN"

## Набор 2. Занятия (сервис 8002, БД booking.db), создание/изменение/удаление только у администратора

    curl 'http://127.0.0.1:8002/classes/'
    curl -X POST 'http://127.0.0.1:8002/classes/new' -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"title":"Пилатес","trainer":"Орлова Е.","starts_at":"2026-12-01T18:00:00","capacity":12}'
    curl -X PUT 'http://127.0.0.1:8002/classes/edit/5' -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' -d '{"capacity":15}'
    curl -X DELETE 'http://127.0.0.1:8002/classes/delete/5' -H "Authorization: Bearer $TOKEN"

## Клиентские действия (нужен токен клиента, например Ивана)

    CT=$(curl -s -X POST 'http://127.0.0.1:8003/auth/login' -H 'Content-Type: application/json' \
      -d '{"email":"ivan@fitlife.local","password":"client123"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

    curl -X POST 'http://127.0.0.1:8001/subscriptions/buy' -H "Authorization: Bearer $CT" -H 'Content-Type: application/json' -d '{"tariff_id":1,"card_token":"tok_visa_4242"}'
    curl 'http://127.0.0.1:8001/subscriptions/active' -H "Authorization: Bearer $CT"
    curl 'http://127.0.0.1:8001/subscriptions/my' -H "Authorization: Bearer $CT"
    curl -X POST 'http://127.0.0.1:8002/bookings/' -H "Authorization: Bearer $CT" -H 'Content-Type: application/json' -d '{"class_id":1}'
    curl 'http://127.0.0.1:8002/bookings/my' -H "Authorization: Bearer $CT"

## Проверка содержимого БД (SQLite)

    cd auth_service && sqlite3 auth.db 'SELECT id,email,name,role FROM user;'
    cd subscriptions_service && sqlite3 subscriptions.db 'SELECT * FROM subscription;'
    cd booking_service && sqlite3 booking.db 'SELECT * FROM booking;'
