# Barbershop: сервис онлайн-записи в барбершоп

Backend-сервис для записи клиентов к мастерам: расчёт свободных слотов, запись на услугу, защита от двойного бронирования.

## Что уже работает

- Мастера, услуги, расписание (рабочие дни, перерывы, выходные)
- Регистрация и вход, телефон клиента обязателен
- Расчёт свободных слотов с учётом длительности услуги, перерывов и уже существующих записей
- Запись через страницу `/book/`
- Защита от двойной записи: `select_for_update` и ограничение в PostgreSQL (`ExclusionConstraint`)
- REST API:
  - `GET /api/masters/`
  - `GET /api/masters/{id}/slots/?date=...&service=...`
  - `POST /api/appointments/` (занятое время даёт 409)
  - `GET /api/my/appointments/` (только свои записи)
  - `DELETE /api/appointments/{id}/` (отмена; чужую запись отменить нельзя, 403)
- Документация API (Swagger): `/api/docs/`
- 38 тестов на pytest, покрытие около 84%
- Запуск одной командой через Docker

## API и Swagger

![Общий список эндпоинтов](docs/swagger-overview.png)

Защита от двойного бронирования — при попытке записаться на занятое время API возвращает `409 Conflict`:

![Ответ 409 на занятый слот](docs/swagger-409.png)

## Технологии

Python, Django, Django REST Framework, drf-spectacular, PostgreSQL, pytest, Docker, Docker Compose

## В планах

- Напоминания через Celery и Redis
- Деплой

## Запуск через Docker

Нужен установленный Docker Desktop.

```
git clone https://github.com/nurtilekzantoroev0-spec/barbershop.git
cd barbershop
docker compose up --build
```

После запуска откройте http://localhost:8000/api/docs/ (Swagger) или http://localhost:8000/book/.

При запуске автоматически применяются миграции и загружаются демо-данные (мастера, услуги, расписание) из `booking/fixtures/demo_data.json`. Повторный запуск не создаёт дублей.
```

Чтобы войти в админку (`/admin/`), создайте администратора:

```
docker compose exec web python manage.py createsuperuser
```

Остановить проект: `docker compose down`.

## Запуск без Docker

1. Клонировать репозиторий и создать виртуальное окружение
2. Установить зависимости: `pip install -r requirements.txt`
3. Создать базу PostgreSQL и задать пароль в переменной окружения `DB_PASSWORD`
4. Применить миграции: `python manage.py migrate`
5. Запустить: `python manage.py runserver`

## Тесты

`pytest`
