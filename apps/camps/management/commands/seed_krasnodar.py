"""
Сид для демо: очистить объекты и создать много новых точек в Краснодарском крае.

Запуск:
  py manage.py seed_krasnodar
  py manage.py seed_krasnodar --password demo123 --no-photos

Примечания:
- Фото: модель использует ImageField, поэтому мы (по возможности) скачиваем JPG по URL и
  сохраняем в MEDIA. Если скачивание не удалось - ставим 1x1 PNG-заглушку.
- Данные предназначены для демо/примера и могут не совпадать с реальными условиями объектов.
"""

from __future__ import annotations

import base64
import random
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from apps.bookings.models import Booking, BookingExtraLine
from apps.camps.models import (
    Amenity,
    Camp,
    CampAmenity,
    CampDayOverride,
    CampExtraService,
    CampImage,
    Review,
)

# Минимальный валидный PNG 1x1 (заглушка для ImageField)
_MINI_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def _placeholder_image(name: str) -> ContentFile:
    return ContentFile(_MINI_PNG, name=name)


def _slug_filename(name: str, ext: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9а-яё]+", "-", s, flags=re.IGNORECASE)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return (s or "camp") + ext


def _download_image(url: str, filename: str, timeout_s: int = 8) -> ContentFile | None:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "MapCamp-DemoSeeder/1.0 (+https://localhost)",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            data = r.read()
        if not data or len(data) < 1024:
            return None
        return ContentFile(data, name=filename)
    except Exception:
        return None


def _unsplash_source_url(query: str) -> str:
    # Важно: это демо-подстановка. Для продакшена лучше хранить свои фото или соблюдать правила источника.
    q = urllib.parse.quote(query)
    return f"https://source.unsplash.com/1600x900/?{q}"


@dataclass(frozen=True)
class CampSpec:
    name: str
    camp_type: str
    price: Decimal
    address: str
    lat: float
    lon: float
    rating: float
    description: str
    amenities: tuple[str, ...]
    photo_query: str
    extras: tuple[tuple[str, str, Decimal], ...] = ()


class Command(BaseCommand):
    help = "Удаляет существующие объекты и создаёт демо-точки Краснодарского края."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="demo123",
            help="Пароль для demo_owner и demo_guest (по умолчанию demo123).",
        )
        parser.add_argument(
            "--no-photos",
            action="store_true",
            help="Не скачивать фото (использовать заглушки).",
        )

    def _ensure_users(self, pwd: str):
        User = get_user_model()
        owner, _ = User.objects.get_or_create(
            username="demo_owner",
            defaults={
                "email": "owner@demo.mapcamp.local",
                "is_owner": True,
                "first_name": "Демо",
                "last_name": "Владелец",
            },
        )
        owner.set_password(pwd)
        owner.is_owner = True
        owner.save()

        guest, _ = User.objects.get_or_create(
            username="demo_guest",
            defaults={
                "email": "guest@demo.mapcamp.local",
                "first_name": "Демо",
                "last_name": "Гость",
            },
        )
        guest.set_password(pwd)
        guest.save()
        return owner, guest

    def _ensure_amenities(self) -> dict[str, Amenity]:
        amenity_specs = [
            ("Wi-Fi", "fa-solid fa-wifi"),
            ("Душ", "fa-solid fa-shower"),
            ("Кухня", "fa-solid fa-kitchen-set"),
            ("Парковка", "fa-solid fa-square-parking"),
            ("Мангальная зона", "fa-solid fa-fire"),
            ("Детская площадка", "fa-solid fa-child-reaching"),
            ("Можно с питомцами", "fa-solid fa-paw"),
            ("Вид на воду", "fa-solid fa-water"),
            ("Вода", "fa-solid fa-faucet"),
            ("Электричество", "fa-solid fa-bolt"),
            ("Прачечная", "fa-solid fa-shirt"),
        ]
        out: dict[str, Amenity] = {}
        for name, icon in amenity_specs:
            a, _ = Amenity.objects.get_or_create(name=name, defaults={"icon": icon})
            out[name] = a
        return out

    def _wipe(self):
        # Зачищаем зависимые сущности, чтобы не оставлять "хвостов".
        BookingExtraLine.objects.all().delete()
        Booking.objects.all().delete()
        Review.objects.all().delete()
        CampDayOverride.objects.all().delete()
        CampExtraService.objects.all().delete()
        CampAmenity.objects.all().delete()
        CampImage.objects.all().delete()
        Camp.objects.all().delete()

    def handle(self, *args, **options):
        pwd: str = options["password"]
        no_photos: bool = bool(options["no_photos"])

        self._wipe()
        owner, guest = self._ensure_users(pwd)
        amenities = self._ensure_amenities()

        specs: list[CampSpec] = [
            CampSpec(
                name='Автокемпинг "Тысяча звезд" (Абрау-Дюрсо)',
                camp_type=Camp.CampType.RV,
                price=Decimal("1800.00"),
                address="с. Абрау-Дюрсо, Краснодарский край",
                lat=44.712008,
                lon=37.592919,
                rating=4.7,
                description="Стоянка для автодомов рядом с озером Абрау. Демо-карточка для примера размещения RV.",
                amenities=("Вода", "Электричество", "Душ", "Парковка"),
                photo_query="abrau dyurso lake camping",
                extras=(
                    ("Подключение к электросети", "16A, сутки.", Decimal("450.00")),
                    ("Прачечная", "Стирка/сушка (1 загрузка).", Decimal("350.00")),
                ),
            ),
            CampSpec(
                name='Автокемпинг "Берег" (Аше, Сочи)',
                camp_type=Camp.CampType.RV,
                price=Decimal("1200.00"),
                address="мкр. Аше, Сочи, Краснодарский край",
                lat=43.958701,
                lon=39.261674,
                rating=4.4,
                description="Кемпинг у моря в районе Лазаревского. Демо-карточка: тихий семейный формат.",
                amenities=("Душ", "Wi-Fi", "Парковка", "Вид на воду", "Электричество"),
                photo_query="black sea coast camping sochi",
                extras=(
                    ("Аренда мангала", "Мангал + решётка.", Decimal("300.00")),
                ),
            ),
            CampSpec(
                name="Лаго-Наки Base Camp",
                camp_type=Camp.CampType.TENT,
                price=Decimal("1100.00"),
                address="Плато Лаго-Наки, Краснодарский край",
                lat=44.0836,
                lon=40.0203,
                rating=4.8,
                description="Высокогорная площадка для палаток: рассветы, тропы и звездное небо. Демо-объект.",
                amenities=("Мангальная зона", "Парковка", "Можно с питомцами"),
                photo_query="lago naki plateau camping",
            ),
            CampSpec(
                name='Глэмпинг "Красная Поляна панорама"',
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("9900.00"),
                address="Красная Поляна, Сочи, Краснодарский край",
                lat=43.6819,
                lon=40.2133,
                rating=4.9,
                description="Сафари-тенты с видом на горы и быстрый доступ к маршрутам. Демо-объект для глэмпинга.",
                amenities=("Wi-Fi", "Душ", "Парковка", "Кухня"),
                photo_query="krasnaya polyana glamping",
                extras=(
                    ("Завтрак", "С 8:00 до 11:00.", Decimal("900.00")),
                    ("Баня", "Сеанс 2 часа.", Decimal("3200.00")),
                ),
            ),
            CampSpec(
                name="Кемпинг «Дюны Анапы»",
                camp_type=Camp.CampType.TENT,
                price=Decimal("900.00"),
                address="Анапа, Краснодарский край",
                lat=44.8950,
                lon=37.3163,
                rating=4.3,
                description="Палаточные места рядом с песчаными пляжами. Демо-точка для примера.",
                amenities=("Душ", "Парковка", "Можно с питомцами"),
                photo_query="anapa dunes camping",
            ),
            CampSpec(
                name="Глэмпинг «Виноградники Тамани»",
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("8200.00"),
                address="ст. Тамань, Краснодарский край",
                lat=45.2052,
                lon=36.7160,
                rating=4.7,
                description="Домики среди виноградников и закаты у моря. Демо-карточка.",
                amenities=("Wi-Fi", "Душ", "Кухня", "Парковка"),
                photo_query="taman vineyards glamping",
                extras=(
                    ("Дегустация", "4 сорта + закуски.", Decimal("1900.00")),
                ),
            ),
            CampSpec(
                name='RV-стоянка "Олимпийский парк"',
                camp_type=Camp.CampType.RV,
                price=Decimal("1600.00"),
                address="Имеретинская низменность, Сочи, Краснодарский край",
                lat=43.4051562,
                lon=39.955194,
                rating=4.5,
                description="Удобная стоянка для автодомов рядом с олимпийскими объектами. Демо-точка.",
                amenities=("Парковка", "Электричество", "Wi‑Fi"),
                photo_query="olympic park sochi rv camping",
            ),
            CampSpec(
                name="Кемпинг «Скала Парус» (Прасковеевка)",
                camp_type=Camp.CampType.TENT,
                price=Decimal("1000.00"),
                address="Прасковеевка, Геленджик, Краснодарский край",
                lat=44.4386157,
                lon=38.1845901,
                rating=4.6,
                description="Палаточный отдых у моря рядом со скалой-достопримечательностью. Демо-объект.",
                amenities=("Вид на воду", "Мангальная зона", "Можно с питомцами"),
                photo_query="parus rock gelendzhik camping",
            ),
            CampSpec(
                name="Глэмпинг «Абрау lake view»",
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("10500.00"),
                address="Абрау-Дюрсо, Краснодарский край",
                lat=44.7069,
                lon=37.5995,
                rating=4.8,
                description="Тенты у озера, терраса и прогулки по набережной. Демо-объект.",
                amenities=("Wi-Fi", "Душ", "Вид на воду", "Парковка"),
                photo_query="abrau lake glamping",
            ),
            CampSpec(
                name='Кемпинг "Горячий ключ - водопады"',
                camp_type=Camp.CampType.TENT,
                price=Decimal("800.00"),
                address="Горячий Ключ, Краснодарский край",
                lat=44.4980898,
                lon=38.954713,
                rating=4.2,
                description="Лесная площадка для палаток в районе маршрутов к водопадам. Демо-точка.",
                amenities=("Парковка", "Можно с питомцами"),
                photo_query="goryachiy klyuch forest camping",
            ),
            CampSpec(
                name='Кемпинг "Геленджик - сосны у моря"',
                camp_type=Camp.CampType.TENT,
                price=Decimal("1300.00"),
                address="Геленджик, Краснодарский край",
                lat=44.5626725,
                lon=38.0768658,
                rating=4.5,
                description="Палаточные места в сосновой зоне недалеко от набережной. Демо-точка.",
                amenities=("Душ", "Парковка", "Вид на воду", "Можно с питомцами"),
                photo_query="gelendzhik pine camping",
            ),
            CampSpec(
                name='Глэмпинг "Утриш - лагуна"',
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("8800.00"),
                address="Большой Утриш, Краснодарский край",
                lat=44.7510,
                lon=37.4630,
                rating=4.7,
                description="Тенты у заповедных бухт и троп. Демо-объект.",
                amenities=("Wi-Fi", "Душ", "Парковка", "Вид на воду"),
                photo_query="utris glamping black sea",
                extras=(
                    ("Йога на рассвете", "Групповое занятие.", Decimal("700.00")),
                ),
            ),
            CampSpec(
                name='RV-стоянка "Туапсе - Кадош"',
                camp_type=Camp.CampType.RV,
                price=Decimal("1400.00"),
                address="Туапсе, Краснодарский край",
                lat=44.1135569,
                lon=39.0323066,
                rating=4.3,
                description="Стоянка для автодомов рядом с лесопарком и видами на море. Демо-точка.",
                amenities=("Вода", "Электричество", "Парковка"),
                photo_query="tuapse rv camping",
            ),
            CampSpec(
                name='Кемпинг "Гуамское ущелье - Мезмай"',
                camp_type=Camp.CampType.TENT,
                price=Decimal("950.00"),
                address="Мезмай, Краснодарский край",
                lat=44.217485,
                lon=39.9643353,
                rating=4.8,
                description="Горный кемпинг у троп и смотровых. Демо-объект.",
                amenities=("Парковка", "Можно с питомцами", "Мангальная зона"),
                photo_query="guamka gorge camping",
            ),
            CampSpec(
                name='Глэмпинг "Хаджох - горные купола"',
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("7600.00"),
                address="п. Каменномостский, Краснодарский край",
                lat=44.2900,
                lon=40.1860,
                rating=4.6,
                description="Купольные домики в предгорьях, вид на лес и горы. Демо-объект.",
                amenities=("Wi-Fi", "Душ", "Кухня", "Парковка"),
                photo_query="mountain dome glamping russia",
            ),
            CampSpec(
                name='Кемпинг "Сочи - 33 водопада (Головинка)"',
                camp_type=Camp.CampType.TENT,
                price=Decimal("1050.00"),
                address="Головинка, Сочи, Краснодарский край",
                lat=43.8394983,
                lon=39.5589564,
                rating=4.4,
                description="Палаточные места рядом с маршрутом к водопадам. Демо-точка.",
                amenities=("Парковка", "Можно с питомцами"),
                photo_query="sochi waterfall camping",
            ),
            CampSpec(
                name='RV-стоянка "Краснодар - парк Галицкого"',
                camp_type=Camp.CampType.RV,
                price=Decimal("1500.00"),
                address="Краснодар, Краснодарский край",
                lat=45.0448,
                lon=39.0321,
                rating=4.2,
                description="Городская стоянка для автодомов для удобного выезда по краю. Демо-точка.",
                amenities=("Парковка", "Электричество", "Wi-Fi"),
                photo_query="krasnodar park camping",
            ),
            CampSpec(
                name='Кемпинг "Новороссийск - мыс Любви"',
                camp_type=Camp.CampType.TENT,
                price=Decimal("1200.00"),
                address="Новороссийск, Краснодарский край",
                lat=44.7239,
                lon=37.7680,
                rating=4.1,
                description="Палаточный отдых с видом на бухту. Демо-точка.",
                amenities=("Вид на воду", "Можно с питомцами"),
                photo_query="novorossiysk bay camping",
            ),
            CampSpec(
                name='Глэмпинг "Сириус - морской бриз"',
                camp_type=Camp.CampType.GLAMPING,
                price=Decimal("11200.00"),
                address="Сириус, Краснодарский край",
                lat=43.4020,
                lon=39.9680,
                rating=4.7,
                description="Комфортные тенты недалеко от моря и прогулочных зон. Демо-объект.",
                amenities=("Wi-Fi", "Душ", "Парковка", "Вид на воду"),
                photo_query="sirius sochi glamping",
            ),
        ]

        # Нормализуем названия удобств (часть выше использует "Вода"/"Электричество" и т.п.)
        # Если нет такого Amenity - не добавляем, чтобы сид не падал.
        def amenity_objs(names: Iterable[str]):
            for n in names:
                a = amenities.get(n)
                if a:
                    yield a

        created = 0
        photos_ok = 0
        photos_failed = 0
        rnd = random.Random(42)

        for spec in specs:
            camp = Camp.objects.create(
                owner=owner,
                name=spec.name,
                description=spec.description,
                camp_type=spec.camp_type,
                price_per_night=spec.price,
                address=spec.address,
                latitude=spec.lat,
                longitude=spec.lon,
                rating=spec.rating,
            )

            for a in amenity_objs(spec.amenities):
                CampAmenity.objects.get_or_create(camp=camp, amenity=a)

            for sort_order, (ename, edesc, eprice) in enumerate(spec.extras):
                CampExtraService.objects.create(
                    camp=camp,
                    name=ename,
                    description=edesc,
                    price=eprice,
                    is_active=True,
                    sort_order=sort_order,
                )

            # Фото: 2 штуки (главное + доп).
            for i in range(2):
                is_main = i == 0
                if no_photos:
                    img = _placeholder_image(f"kras_{camp.pk}_{i}.png")
                    photos_failed += 1
                else:
                    # Берём разные запросы, чтобы изображения отличались.
                    q = spec.photo_query + ("" if i == 0 else " nature")
                    url = _unsplash_source_url(q)
                    filename = _slug_filename(f"{camp.name}-{i+1}", ".jpg")
                    img = _download_image(url, filename=filename) or _placeholder_image(
                        f"kras_{camp.pk}_{i}.png"
                    )
                    if img.name.endswith(".png"):
                        photos_failed += 1
                    else:
                        photos_ok += 1

                CampImage.objects.create(camp=camp, image=img, is_main=is_main)

            # Пара демо-отзывов.
            Review.objects.create(
                camp=camp,
                user=guest,
                rating=rnd.choice([4, 5]),
                comment="Демо-отзыв: красиво, чисто, удобства соответствуют описанию.",
            )

            created += 1

        self.stdout.write(self.style.SUCCESS(f"Готово: создано объектов: {created}"))
        if no_photos:
            self.stdout.write(
                self.style.WARNING(
                    "Фото не скачивались (--no-photos). Везде стоят заглушки 1x1 PNG."
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Фото: скачано JPG: {photos_ok}, заглушек поставлено: {photos_failed}."
                )
            )
