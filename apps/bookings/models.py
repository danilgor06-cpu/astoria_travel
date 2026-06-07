from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.bookings.services import calculate_stay_total_price
from apps.camps.models import Camp


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Ожидает подтверждения'
        CONFIRMED = 'confirmed', 'Подтверждено'
        CANCELED = 'canceled', 'Отменено'
        COMPLETED = 'completed', 'Завершено'

    class PaymentStatus(models.TextChoices):
        NOT_REQUIRED = 'not_required', 'Оплата при заезде'
        AWAITING = 'awaiting', 'Ожидает оплаты'
        PAID = 'paid', 'Оплачено'
        FAILED = 'failed', 'Ошибка оплаты'

    class PaymentMethod(models.TextChoices):
        ON_ARRIVAL = 'on_arrival', 'При заезде'
        DEMO_ONLINE = 'demo_online', 'Онлайн (демо-оплата)'

    camp = models.ForeignKey(
        Camp,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='bookings',
    )
    check_in_date = models.DateField()
    check_out_date = models.DateField()
    accommodation_total = models.DecimalField(
        'Проживание, ₽',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
    )
    extras_total = models.DecimalField(
        'Доп. услуги, ₽',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0'),
    )
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    payment_method = models.CharField(
        'Способ оплаты',
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.ON_ARRIVAL,
    )
    payment_status = models.CharField(
        'Статус оплаты',
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.NOT_REQUIRED,
    )
    paid_at = models.DateTimeField('Оплачено', null=True, blank=True)
    payment_external_id = models.CharField(
        'ID платежа (провайдер)',
        max_length=120,
        blank=True,
    )
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Booking'
        verbose_name_plural = 'Bookings'

    def __str__(self):
        return f'{self.camp} — {self.user} ({self.check_in_date}–{self.check_out_date})'

    def clean(self):
        super().clean()
        today = timezone.now().date()
        if self.check_in_date and self.check_in_date < today:
            raise ValidationError({
                'check_in_date': 'Check-in date must be today or later.',
            })
        if (
            self.check_in_date
            and self.check_out_date
            and self.check_out_date <= self.check_in_date
        ):
            raise ValidationError({
                'check_out_date': 'Check-out date must be after check-in date.',
            })

    def recalculate_amounts(self):
        self.accommodation_total = calculate_stay_total_price(
            self.camp, self.check_in_date, self.check_out_date
        )
        if self.pk:
            agg = self.extra_lines.aggregate(
                s=Coalesce(
                    Sum('line_total'),
                    Value(Decimal('0'), output_field=DecimalField(max_digits=12, decimal_places=2)),
                )
            )
            self.extras_total = agg['s'] or Decimal('0')
        else:
            self.extras_total = Decimal('0')
        self.total_price = self.accommodation_total + self.extras_total

    def save(self, *args, **kwargs):
        self.full_clean()
        self.recalculate_amounts()
        super().save(*args, **kwargs)

    def is_available(self):
        if not self.camp_id or not self.check_in_date or not self.check_out_date:
            return False

        qs = Booking.objects.filter(
            camp_id=self.camp_id,
            status=self.Status.CONFIRMED,
        )
        if self.pk:
            qs = qs.exclude(pk=self.pk)

        overlapping = qs.filter(
            check_in_date__lt=self.check_out_date,
            check_out_date__gt=self.check_in_date,
        )
        return not overlapping.exists()


class BookingExtraLine(models.Model):
    """Выбранные доп. услуги в составе брони (снимок цены)."""

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='extra_lines',
    )
    service = models.ForeignKey(
        'camps.CampExtraService',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='booking_lines',
    )
    name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveSmallIntegerField(default=1)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'Строка доп. услуги'
        verbose_name_plural = 'Доп. услуги в брони'
        ordering = ('pk',)

    def __str__(self):
        return f'{self.booking_id}: {self.name} ×{self.quantity}'

    def save(self, *args, **kwargs):
        q = self.quantity or 1
        self.quantity = q
        self.line_total = (self.unit_price or Decimal('0')) * Decimal(q)
        super().save(*args, **kwargs)
