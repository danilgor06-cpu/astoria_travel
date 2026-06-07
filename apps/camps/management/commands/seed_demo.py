"""
Наполнение БД демо-данными для локальной разработки и презентаций.
Повторный запуск безопасен: используется get_or_create по понятным ключам.

Пример:
  py manage.py seed_demo
  py manage.py seed_demo --password mysecret
"""

import base64
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.camps.models import (
    Amenity,
    Camp,
    CampAmenity,
    CampExtraService,
    CampImage,
    Review,
)
from apps.news.models import NewsArticle

# Минимальный валидный PNG 1×1 (заглушка для ImageField)
_MINI_PNG = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
)


def _placeholder_image(name: str) -> ContentFile:
    return ContentFile(_MINI_PNG, name=name)


class Command(BaseCommand):
    help = 'Создаёт демо-пользователей, кемпинги, удобства, новости и отзывы.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--password',
            default='demo123',
            help='Пароль для demo_owner и demo_guest (по умолчанию demo123).',
        )

    def handle(self, *args, **options):
        pwd = options['password']
        User = get_user_model()

        owner, created = User.objects.get_or_create(
            username='demo_owner',
            defaults={
                'email': 'owner@demo.mapcamp.local',
                'is_owner': True,
                'first_name': 'Демо',
                'last_name': 'Владелец',
            },
        )
        owner.set_password(pwd)
        owner.is_owner = True
        owner.save()
        self.stdout.write(
            self.style.SUCCESS(
                f"Владелец: username=demo_owner, password={pwd!r} "
                f'({"создан" if created else "обновлён пароль"})'
            )
        )

        guest, g_created = User.objects.get_or_create(
            username='demo_guest',
            defaults={
                'email': 'guest@demo.mapcamp.local',
                'first_name': 'Демо',
                'last_name': 'Гость',
            },
        )
        guest.set_password(pwd)
        guest.save()
        self.stdout.write(
            self.style.SUCCESS(
                f"Гость: username=demo_guest, password={pwd!r} "
                f'({"создан" if g_created else "обновлён пароль"})'
            )
        )

        amenity_specs = [
            ('Wi‑Fi', 'fa-solid fa-wifi'),
            ('Душ', 'fa-solid fa-shower'),
            ('Кухня', 'fa-solid fa-kitchen-set'),
            ('Парковка', 'fa-solid fa-square-parking'),
            ('Мангальная зона', 'fa-solid fa-fire'),
            ('Детская площадка', 'fa-solid fa-child-reaching'),
            ('Можно с питомцами', 'fa-solid fa-paw'),
            ('Вид на воду', 'fa-solid fa-water'),
        ]
        amenities = {}
        for name, icon in amenity_specs:
            a, _ = Amenity.objects.get_or_create(name=name, defaults={'icon': icon})
            amenities[name] = a

        camps_data = [
            {
                'name': 'Береговая поляна',
                'camp_type': Camp.CampType.TENT,
                'price': Decimal('1200.00'),
                'address': 'Ленинградская обл., Приозерский р-н',
                'lat': 60.1283,
                'lon': 30.2676,
                'rating': 4.6,
                'description': 'Тихий лесной кемпинг у озера: места для палаток, общая кухня и костровая зона. '
                'Подходит для семей с детьми и небольших компаний.',
                'amenities': ['Wi‑Fi', 'Душ', 'Мангальная зона', 'Вид на воду', 'Парковка'],
                'extras': [
                    ('Аренда палатки (2 места)', 'Палатка и карематы на сутки.', Decimal('800.00')),
                    ('Дрова (короб)', 'Сухие дрова для костра.', Decimal('350.00')),
                ],
            },
            {
                'name': 'Сосны и звёзды — глэмпинг',
                'camp_type': Camp.CampType.GLAMPING,
                'price': Decimal('8900.00'),
                'address': 'Карелия, Пряжинский р-н',
                'lat': 61.6586,
                'lon': 33.6200,
                'rating': 4.9,
                'description': 'Домики с панорамными окнами, завтраки и сауна на берегу. '
                'Идеально для отдыха без снаряжения.',
                'amenities': ['Wi‑Fi', 'Душ', 'Кухня', 'Парковка', 'Вид на воду'],
                'extras': [
                    ('Завтрак', 'Шведский стол 8:00–11:00.', Decimal('900.00')),
                    ('Сауна 2 ч', 'Приватная сауна у воды.', Decimal('2500.00')),
                ],
            },
            {
                'name': 'Стоянка «Дорога к северу»',
                'camp_type': Camp.CampType.RV,
                'price': Decimal('2100.00'),
                'address': 'Мурманская обл., трасса Р-21',
                'lat': 68.9707,
                'lon': 33.0749,
                'rating': 4.2,
                'description': 'Площадки с электричеством для автодомов и караванов, круглосуточный заезд. '
                'Рядом кафе и заправка.',
                'amenities': ['Парковка', 'Душ', 'Wi‑Fi'],
                'extras': [
                    ('Подключение к электросети', 'До 16 А, сутки.', Decimal('400.00')),
                ],
            },
            {
                'name': 'Урочище Тихая Речка',
                'camp_type': Camp.CampType.TENT,
                'price': Decimal('950.00'),
                'address': 'Тверская обл., Осташковский р-н',
                'lat': 57.1450,
                'lon': 33.1150,
                'rating': 4.4,
                'description': 'Палаточный лагерь на песчаной косе. Рыбалка, каноэ, минимум цивилизации — максимум природы.',
                'amenities': ['Мангальная зона', 'Вид на воду', 'Можно с питомцами'],
                'extras': [
                    ('Прокат каноэ', 'На день, жилеты включены.', Decimal('1200.00')),
                ],
            },
            {
                'name': 'Холмы Алтая Base Camp',
                'camp_type': Camp.CampType.TENT,
                'price': Decimal('1500.00'),
                'address': 'Алтайский край, Манжерок',
                'lat': 51.8333,
                'lon': 85.7833,
                'rating': 4.7,
                'description': 'База для треккинга и рафтинга: палаточные места, сухой туалет, навесы от дождя.',
                'amenities': ['Мангальная зона', 'Парковка', 'Детская площадка'],
                'extras': [
                    ('Трансфер до старта маршрута', 'Минивэн до 8 человек.', Decimal('3500.00')),
                ],
            },
            {
                'name': 'Домики у виноградника',
                'camp_type': Camp.CampType.GLAMPING,
                'price': Decimal('7200.00'),
                'address': 'Краснодарский край, Темрюкский р-н',
                'lat': 45.3569,
                'lon': 37.3889,
                'rating': 4.8,
                'description': 'Мини-домики среди лозы, бассейн и дегустации местных вин по выходным.',
                'amenities': ['Wi‑Fi', 'Душ', 'Кухня', 'Парковка', 'Мангальная зона'],
                'extras': [
                    ('Дегустация', '4 сорта + сырная тарелка.', Decimal('1900.00')),
                ],
            },
        ]

        for i, spec in enumerate(camps_data):
            camp, c_created = Camp.objects.get_or_create(
                owner=owner,
                name=spec['name'],
                defaults={
                    'description': spec['description'],
                    'camp_type': spec['camp_type'],
                    'price_per_night': spec['price'],
                    'address': spec['address'],
                    'latitude': spec['lat'],
                    'longitude': spec['lon'],
                    'rating': spec['rating'],
                },
            )
            if not c_created:
                # Обновим координаты/цену, если меняли сид только для демо
                camp.description = spec['description']
                camp.camp_type = spec['camp_type']
                camp.price_per_night = spec['price']
                camp.address = spec['address']
                camp.latitude = spec['lat']
                camp.longitude = spec['lon']
                camp.rating = spec['rating']
                camp.save()

            for aname in spec['amenities']:
                am = amenities.get(aname)
                if am:
                    CampAmenity.objects.get_or_create(camp=camp, amenity=am)

            for sort_order, (ename, edesc, eprice) in enumerate(spec.get('extras', [])):
                CampExtraService.objects.get_or_create(
                    camp=camp,
                    name=ename,
                    defaults={
                        'description': edesc,
                        'price': eprice,
                        'is_active': True,
                        'sort_order': sort_order,
                    },
                )

            if not camp.images.exists():
                for j in range(2):
                    CampImage.objects.create(
                        camp=camp,
                        image=_placeholder_image(f'seed_{camp.pk}_{j}.png'),
                        is_main=(j == 0),
                    )

            rev, _ = Review.objects.get_or_create(
                camp=camp,
                user=guest,
                defaults={
                    'rating': 5 if i % 2 == 0 else 4,
                    'comment': 'Демо-отзыв: площадка понравилась, заезжали на выходных. '
                    'Удобства соответствуют описанию.',
                },
            )

            self.stdout.write(f"  Кемпинг: {camp.name} ({'новый' if c_created else 'есть'})")

        news_items = [
            {
                'title': 'Сезон 2026: что нового на MapCamp',
                'slug': 'season-2026-updates',
                'excerpt': 'Фильтры по типу размещения, демо-оплата и карта объектов.',
                'body': 'Мы обновили каталог и карту: проще найти кемпинг, глэмпинг или стоянку для автодома. '
                'Для владельцев — кабинет с календарём и бронированиями.\n\n'
                'Следите за обновлениями: скоро подключим реальные платежи.',
            },
            {
                'title': 'Как выбрать площадку для первого выезда',
                'slug': 'how-to-choose-first-trip',
                'excerpt': 'Короткий чек-лист: инфраструктура, даты и бронь.',
                'body': '1) Определитесь с типом отдыха — палатка, домик или автодом.\n'
                '2) Проверьте удобства: душ, кухня, электричество.\n'
                '3) Забронируйте даты заранее в пик сезона.\n\n'
                'На карте MapCamp можно сравнить цены за ночь и почитать отзывы.',
            },
            {
                'title': 'Владельцам: как заполнить карточку объекта',
                'slug': 'owners-fill-listing',
                'excerpt': 'Качественные фото и честное описание повышают доверие.',
                'body': 'Добавьте фото в разное время суток, укажите точку на карте и актуальную цену. '
                'Не забудьте про дополнительные услуги — гости часто заказывают завтраки и аренду снаряжения.',
            },
        ]

        now = timezone.now()
        for i, item in enumerate(news_items):
            NewsArticle.objects.get_or_create(
                slug=item['slug'],
                defaults={
                    'title': item['title'],
                    'excerpt': item['excerpt'],
                    'body': item['body'],
                    'published_at': now - timedelta(days=10 - i * 2),
                    'is_published': True,
                },
            )

        self.stdout.write(self.style.SUCCESS(f'Новостей в каталоге: {len(news_items)} (get_or_create по slug)'))

        self.stdout.write(
            self.style.SUCCESS(
                '\nГотово. Откройте главную и карту — объекты и новости должны отображаться.\n'
                'Вход владельца: /owner/ как demo_owner\n'
                'Админка: создайте суперпользователя командой: py manage.py createsuperuser'
            )
        )
