from datetime import timedelta
from decimal import Decimal


def camp_range_blocked(camp_id, check_in, check_out):
    from apps.camps.models import CampDayOverride

    d = check_in
    while d < check_out:
        if CampDayOverride.objects.filter(
            camp_id=camp_id, date=d, is_blocked=True
        ).exists():
            return True
        d += timedelta(days=1)
    return False


def camp_dates_conflict(camp_id, check_in, check_out, exclude_booking_pk=None):
    if camp_range_blocked(camp_id, check_in, check_out):
        return True

    from .models import Booking

    qs = (
        Booking.objects.filter(camp_id=camp_id)
        .exclude(status=Booking.Status.CANCELED)
        .filter(
            check_in_date__lt=check_out,
            check_out_date__gt=check_in,
        )
    )
    if exclude_booking_pk:
        qs = qs.exclude(pk=exclude_booking_pk)
    return qs.exists()


def calculate_stay_total_price(camp, check_in, check_out):
    from apps.camps.models import CampDayOverride

    if not check_in or not check_out or check_out <= check_in:
        return Decimal('0')
    total = Decimal('0')
    d = check_in
    while d < check_out:
        ov = CampDayOverride.objects.filter(camp_id=camp.pk, date=d).first()
        if ov and ov.special_price is not None:
            total += ov.special_price
        else:
            total += camp.price_per_night
        d += timedelta(days=1)
    return total


def send_booking_notifications(booking):
    owner = booking.camp.owner
    owner_addr = getattr(owner, 'email', '') or f'(no email, user id={owner.pk})'
    lines = list(booking.extra_lines.all())
    extras_txt = (
        '; '.join(f'{ln.name} ×{ln.quantity} = {ln.line_total} ₽' for ln in lines)
        if lines
        else 'без доп. услуг'
    )
    pay = f'{booking.get_payment_method_display()} / {booking.get_payment_status_display()}'
    print(
        f'[EMAIL TO CLIENT] To: {booking.email} | '
        f'Subject: Астория — бронирование #{booking.pk} | '
        f'Camp: {booking.camp.name}, {booking.check_in_date}–{booking.check_out_date}, '
        f'проживание {booking.accommodation_total} ₽, допы {booking.extras_total} ₽, '
        f'итого {booking.total_price} RUB, {pay}, статус: {booking.get_status_display()} | '
        f'Доп: {extras_txt}'
    )
    print(
        f'[EMAIL TO OWNER] To: {owner_addr} | '
        f'Subject: Новая бронь #{booking.pk} | '
        f'Camp: {booking.camp.name}, guest: {booking.full_name}, '
        f'{booking.check_in_date}–{booking.check_out_date}, '
        f'итого {booking.total_price} RUB, {pay} | Доп: {extras_txt}'
    )
