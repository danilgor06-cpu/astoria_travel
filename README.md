# Астория

Веб-приложение на Django для поиска и бронирования кемпингов и глэмпингов: карта, фильтры, личный кабинет гостя и владельца.

## Требования

- Python 3.11+
- pip

## Установка

1. Клонируйте репозиторий и перейдите в каталог проекта:

```bash
cd campbooking
```

2. Создайте виртуальное окружение (рекомендуется) и установите зависимости:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

3. Создайте файл `.env` в корне `campbooking` (рядом с `manage.py`). Пример переменных:

```
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

4. Примените миграции:

```bash
python manage.py migrate
```

5. Создайте суперпользователя для доступа к `/admin/`:

```bash
python manage.py createsuperuser
```

## Запуск

Из каталога с `manage.py`:

```bash
python manage.py runserver
```

Сайт: http://127.0.0.1:8000/

Админка: http://127.0.0.1:8000/admin/

Для кастомных страниц **404** и **500** установите `DEBUG=False` в `.env` (и при необходимости настройте `ALLOWED_HOSTS`).

## Структура проекта

```
campbooking/
├── manage.py
├── requirements.txt
├── .env                    # не коммитить секреты
├── db.sqlite3              # SQLite при разработке
├── campbooking/            # настройки проекта
│   ├── settings.py
│   ├── urls.py
│   ├── handlers.py         # обработчики 404/500
│   └── wsgi.py
├── apps/
│   ├── accounts/           # пользователи, регистрация, профиль
│   ├── camps/            # кемпинги, отзывы, дневные правила (календарь владельца)
│   ├── bookings/         # бронирования
│   ├── maps/               # главная страница с картой
│   └── owner/              # кабинет владельца
├── templates/              # шаблоны (base, maps, camps, owner, registration, 404/500)
├── static/                 # css, js
└── media/                  # загрузки (аватары, фото кемпингов)
```

Основные URL:

- `/` — карта и список объектов
- `/accounts/` — вход, регистрация, профиль
- `/camps/<id>/` — карточка кемпинга
- `/booking/` — создание и «мои бронирования»
- `/owner/` — панель владельца (нужен флаг «Владелец» при регистрации или в админке)
- `/api/camps/filter/` — JSON для карты и фильтров

## Лицензия

Учебный/демо-проект.
