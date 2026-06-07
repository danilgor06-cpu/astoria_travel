from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Camp(models.Model):
    class CampType(models.TextChoices):
        TENT = 'tent', 'Кемпинг / палатки'
        GLAMPING = 'glamping', 'Глэмпинг'
        RV = 'rv', 'Автодом / RV'

    name = models.CharField(max_length=255)
    description = models.TextField()
    camp_type = models.CharField(max_length=20, choices=CampType.choices)
    price_per_night = models.DecimalField(max_digits=10, decimal_places=2)
    address = models.CharField(max_length=500)
    latitude = models.FloatField()
    longitude = models.FloatField()
    rating = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='camps',
    )
    amenities = models.ManyToManyField(
        'Amenity',
        through='CampAmenity',
        related_name='camps',
        blank=True,
    )

    class Meta:
        verbose_name = 'Camp'
        verbose_name_plural = 'Camps'

    def __str__(self):
        return self.name


class CampImage(models.Model):
    camp = models.ForeignKey(
        Camp,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='camps/')
    is_main = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Camp image'
        verbose_name_plural = 'Camp images'

    def __str__(self):
        return f'{self.camp.name} image'


class Amenity(models.Model):
    name = models.CharField(max_length=100)
    icon = models.CharField(
        max_length=100,
        help_text='Icon CSS class (e.g. Font Awesome)',
    )

    class Meta:
        verbose_name = 'Amenity'
        verbose_name_plural = 'Amenities'

    def __str__(self):
        return self.name


class CampAmenity(models.Model):
    camp = models.ForeignKey(Camp, on_delete=models.CASCADE)
    amenity = models.ForeignKey(Amenity, on_delete=models.CASCADE)

    class Meta:
        verbose_name = 'Camp amenity'
        verbose_name_plural = 'Camp amenities'
        constraints = [
            models.UniqueConstraint(
                fields=('camp', 'amenity'),
                name='unique_camp_amenity',
            ),
        ]

    def __str__(self):
        return f'{self.camp} — {self.amenity}'


class Review(models.Model):
    camp = models.ForeignKey(
        Camp,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='camp_reviews',
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Review'
        verbose_name_plural = 'Reviews'

    def __str__(self):
        return f'{self.camp} — {self.user} ({self.rating})'


class CampDayOverride(models.Model):
    """Per-day block or special price for a camp (owner calendar)."""

    camp = models.ForeignKey(
        Camp,
        on_delete=models.CASCADE,
        related_name='day_overrides',
    )
    date = models.DateField()
    is_blocked = models.BooleanField(default=True)
    special_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = 'Camp day override'
        verbose_name_plural = 'Camp day overrides'
        constraints = [
            models.UniqueConstraint(
                fields=('camp', 'date'),
                name='unique_camp_day_override',
            ),
        ]

    def __str__(self):
        return f'{self.camp} {self.date}'


class CampExtraService(models.Model):
    """Дополнительная услуга у площадки (завтрак, аренда снаряжения и т.д.)."""

    camp = models.ForeignKey(
        Camp,
        on_delete=models.CASCADE,
        related_name='extra_services',
    )
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    price = models.DecimalField('Цена, ₽', max_digits=10, decimal_places=2)
    is_active = models.BooleanField('Активна', default=True)
    sort_order = models.PositiveSmallIntegerField('Порядок', default=0)

    class Meta:
        verbose_name = 'Доп. услуга'
        verbose_name_plural = 'Доп. услуги'
        ordering = ('sort_order', 'pk')

    def __str__(self):
        return f'{self.camp.name} — {self.name}'
