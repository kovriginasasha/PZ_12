# Запуск FitLife через Docker

## Требования
Установленный и запущенный Docker Desktop.

## Запуск
Из корневой папки проекта:

```bash
docker compose up --build
```

После запуска:
- Frontend: http://localhost:8080
- Авторизация Swagger: http://localhost:8003/docs
- Абонементы Swagger: http://localhost:8001/docs
- Запись на тренировки Swagger: http://localhost:8002/docs

Демо-аккаунты:
- Администратор: admin@fitlife.local / admin123
- Клиент: ivan@fitlife.local / client123

## Остановка
```bash
docker compose down
```

## Остановка с удалением данных
```bash
docker compose down -v
```
ВНИМАНИЕ: `-v` удаляет именованные тома с данными SQLite. Не используйте эту команду, если хотите сохранить пользователей, тарифы и записи.

## Просмотр состояния и логов
```bash
docker compose ps
docker compose logs -f
docker compose logs -f auth
docker compose logs -f booking
docker compose logs -f subscriptions
```

SQLite хранится в отдельных именованных Docker volumes. При обычном `docker compose down` данные сохраняются.
