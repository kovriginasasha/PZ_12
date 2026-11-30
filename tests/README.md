# Тестирование FitLife

Тесты проверяют API трёх микросервисов: авторизации, абонементов и записи на тренировки.

## Установка и запуск (из корня fitlife_auth)

```bash
source venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m pytest -v
```

Тесты создают временные SQLite-базы в каталоге pytest и не используют рабочие файлы `auth.db`, `booking.db` и `subscriptions.db`. Проверка записи на тренировку использует заглушку для ответа сервиса абонементов, чтобы отдельно проверить логику booking-сервиса.
