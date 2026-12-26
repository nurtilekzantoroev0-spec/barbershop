# Barbershop: сервис онлайн-записи в барбершоп

Backend-сервис для записи клиентов к мастерам: расчёт свободных слотов, запись на услугу, защита от двойного бронирования.

**Живой сайт:** https://barbershop-fn8l.onrender.com/book/  
Первое открытие может занять до минуты — бесплатный сервис Render «просыпается».

## Что уже работает

- Мастера, услуги, расписание (рабочие дни, перерывы, выходные)
- Регистрация и вход, телефон клиента обязателен
- Расчёт свободных слотов с учётом длительности услуги, перерывов и уже существующих записей
- Запись через страницу `/book/`
- Страница «Мои записи» (`/my/`): список своих записей и кнопка «Оставить отзыв» у выполненных
- Отзывы о мастерах: оценка 1-5, один отзыв на выполненную запись, средний рейтинг и количество отзывов в списке мастеров
- Защита от двойной записи: `select_for_update` и ограничение в PostgreSQL (`ExclusionConstraint`)
- REST API:
  - `GET /api/masters/` (с рейтингом и количеством отзывов)
  - `GET /api/masters/{id}/slots/?date=...&service=...`
  - `POST /api/appointments/` (занятое время даёт 409)
  - `GET /api/my/appointments/` (только свои записи)
  - `DELETE /api/appointments/{id}/` (отмена; чужую запись отменить нельзя, 403)
  - `POST /api/reviews/` (только после выполненной записи, только свою)
- Документация API (Swagger): `/api/docs/`
- 57 тестов на pytest, покрытие около ПРОЦЕНТ% 88%
- Запуск одной командой через Docker

## Страницы клиента

Запись на удобное время:

![Страница записи](docs/page-book.png)

Подтверждение и готовая запись:

![Подтверждение записи](docs/page-confirm.png)
![Запись создана](docs/page-done.png)

Мои записи и отзывы:

![Мои записи](docs/page-my-appointments.png)
![Форма отзыва](docs/page-review.png)

Регистрация и профиль:

![Регистрация](docs/page-register.png)
![Профиль](docs/page-profile.jpg)

## Защита от двойного бронирования

Проблема: два клиента одновременно нажимают «Записаться» на один и тот же слот — без защиты оба запроса могут пройти проверку и создать две записи.

Решение двухуровневое:
1. **Транзакция + `select_for_update`** — при создании записи строка мастера/слота блокируется на время транзакции, второй запрос ждёт и видит уже занятое время.
2. **`ExclusionConstraint` в PostgreSQL** — на уровне БД запрещает пересечение временных интервалов для одного мастера, даже если проверка в коде не сработала.

Если слот занят, API возвращает `409 Conflict` (`{"detail": "Это время недоступно"}`). Гонка проверяется двухпоточным тестом в `pytest` (всего 57 тестов, покрытие ~88%).

## API и Swagger

![Общий список эндпоинтов](docs/swagger-overview.png)

Защита от двойного бронирования — при попытке записаться на занятое время API возвращает `409 Conflict`:

![Ответ 409 на занятый слот](docs/swagger-409.png)

## Архитектура

```
Браузер / Swagger UI
        │
        ▼
Django + DRF (views / serializers)
        │
        ├── core.services (расчёт слотов, создание записи)
        │
        ▼
PostgreSQL (ExclusionConstraint, select_for_update)
```

Статика отдаётся через WhiteNoise, приложение запускает Gunicorn, хостинг Render.


## Технологии

Python, Django, Django REST Framework, drf-spectacular, PostgreSQL, pytest, Docker, Docker Compose, WhiteNoise, Gunicorn, Render

## В планах

- Напоминания через Celery и Redis

## Запуск через Docker

Нужен установленный Docker Desktop.

```bash
git clone https://github.com/nurtilekzantoroev0-spec/barbershop.git
cd barbershop
docker compose up --build
```

После запуска откройте http://localhost:8000/api/docs/ (Swagger) или http://localhost:8000/book/.

При запуске автоматически применяются миграции и загружаются демо-данные (мастера, услуги, расписание) из `booking/fixtures/demo_data.json`. Повторный запуск не создаёт дублей.

Чтобы войти в админку (`/admin/`), создайте администратора:

```bash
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