from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from apps.camps.models import Camp, CampExtraService
from apps.camps.views import _user_can_review_camp

from .forms import CreateBookingForm
from .models import Booking, BookingExtraLine
from .services import (
    calculate_stay_total_price,
    camp_dates_conflict,
    send_booking_notifications,
)


def _pricing(camp, check_in, check_out):
    if not check_in or not check_out or not isinstance(check_in, date) or not isinstance(check_out, date):
        return 0, Decimal('0')
    if check_out <= check_in:
        return 0, Decimal('0')
    nights = (check_out - check_in).days
    total = calculate_stay_total_price(camp, check_in, check_out)
    return nights, total


def _extras_total_from_post(request, camp):
    allowed = set(
        CampExtraService.objects.filter(camp_id=camp.pk, is_active=True).values_list('pk', flat=True)
    )
    total = Decimal('0')
    lines = []
    for sid in allowed:
        raw = (request.POST.get(f'extra_qty_{sid}') or '0').strip()
        if not raw.isdigit():
            continue
        qty = int(raw)
        if qty < 1:
            continue
        qty = min(qty, 50)
        svc = CampExtraService.objects.filter(pk=sid, camp_id=camp.pk).first()
        if not svc:
            continue
        line_total = svc.price * Decimal(qty)
        total += line_total
        lines.append((svc, qty))
    return total, lines


def _can_view_booking(user, booking):
    return booking.user_id == user.id or booking.camp.owner_id == user.id


@login_required
def create_booking_view(request, camp_id):
    camp = get_object_or_404(
        Camp.objects.select_related('owner').prefetch_related(
            Prefetch(
                'extra_services',
                queryset=CampExtraService.objects.filter(is_active=True).order_by('sort_order', 'pk'),
            )
        ),
        pk=camp_id,
    )
    extra_services = list(camp.extra_services.all())

    initial = {}
    if request.method == 'GET':
        ci = parse_date(request.GET.get('check_in', '') or '')
        co = parse_date(request.GET.get('check_out', '') or '')
        if ci and co:
            initial = {'check_in_date': ci, 'check_out_date': co}

    if request.method == 'POST':
        form = CreateBookingForm(request.POST)
        if form.is_valid():
            ci = form.cleaned_data['check_in_date']
            co = form.cleaned_data['check_out_date']
            if camp_dates_conflict(camp.pk, ci, co):
                messages.error(
                    request,
                    'Выбранные даты больше недоступны. Обновите страницу кемпинга.',
                )
            else:
                pm = form.cleaned_data['payment_method']
                if pm == Booking.PaymentMethod.ON_ARRIVAL:
                    pay_status = Booking.PaymentStatus.NOT_REQUIRED
                else:
                    pay_status = Booking.PaymentStatus.AWAITING

                _, lines_spec = _extras_total_from_post(request, camp)

                with transaction.atomic():
                    booking = Booking(
                        camp=camp,
                        user=request.user,
                        check_in_date=ci,
                        check_out_date=co,
                        full_name=form.cleaned_data['full_name'],
                        phone=form.cleaned_data['phone'],
                        email=form.cleaned_data['email'],
                        comment=form.cleaned_data.get('comment', ''),
                        status=Booking.Status.PENDING,
                        payment_method=pm,
                        payment_status=pay_status,
                        total_price=Decimal('0'),
                    )
                    booking.save()
                    for svc, qty in lines_spec:
                        BookingExtraLine.objects.create(
                            booking=booking,
                            service=svc,
                            name=svc.name,
                            unit_price=svc.price,
                            quantity=qty,
                        )
                    booking.save()

                send_booking_notifications(booking)

                if pay_status == Booking.PaymentStatus.AWAITING:
                    messages.info(
                        request,
                        'Бронирование создано. Завершите демо-оплату — это имитация, без списания средств.',
                    )
                    return redirect('bookings:payment', pk=booking.pk)

                messages.success(request, 'Бронирование создано. Ожидайте подтверждения.')
                return redirect('bookings:detail', pk=booking.pk)
        messages.error(request, 'Проверьте корректность данных бронирования.')
    else:
        form = CreateBookingForm(initial=initial) if initial else CreateBookingForm()

    ci = co = None
    if form.is_bound:
        ci = parse_date(form.data.get('check_in_date', '') or '')
        co = parse_date(form.data.get('check_out_date', '') or '')
    if not ci or not co:
        ci = parse_date(request.GET.get('check_in', '') or '')
        co = parse_date(request.GET.get('check_out', '') or '')
    if (not ci or not co) and initial:
        ci = initial.get('check_in_date')
        co = initial.get('check_out_date')

    nights, accommodation_total = _pricing(camp, ci, co)
    if form.is_bound:
        post_extras, _ = _extras_total_from_post(request, camp)
    else:
        post_extras = Decimal('0')
    preview_grand = accommodation_total + post_extras

    return render(
        request,
        'bookings/create_booking.html',
        {
            'camp': camp,
            'form': form,
            'check_in': ci,
            'check_out': co,
            'nights': nights,
            'accommodation_total': accommodation_total,
            'extra_services': extra_services,
            'preview_grand': preview_grand,
        },
    )


@login_required
def booking_detail_view(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('camp', 'camp__owner', 'user')
        .prefetch_related('extra_lines'),
        pk=pk,
    )
    if not _can_view_booking(request.user, booking):
        raise Http404
    can_review_camp = (
        request.user == booking.user
        and _user_can_review_camp(request.user, booking.camp)
    )
    return render(
        request,
        'bookings/booking_detail.html',
        {
            'booking': booking,
            'can_review_camp': can_review_camp,
        },
    )


@login_required
def booking_payment_view(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('camp').prefetch_related('extra_lines'),
        pk=pk,
        user=request.user,
    )
    if booking.payment_method != Booking.PaymentMethod.DEMO_ONLINE:
        messages.info(request, 'Для этой брони выбрана оплата при заезде.')
        return redirect('bookings:detail', pk=booking.pk)
    if booking.payment_status != Booking.PaymentStatus.AWAITING:
        return redirect('bookings:detail', pk=booking.pk)

    if request.method == 'POST':
        from django.utils import timezone

        updated = Booking.objects.filter(
            pk=booking.pk,
            payment_status=Booking.PaymentStatus.AWAITING,
        ).update(
            payment_status=Booking.PaymentStatus.PAID,
            paid_at=timezone.now(),
            payment_external_id=f'demo-{booking.pk}',
        )
        if updated:
            messages.success(request, 'Демо-оплата прошла успешно (реальный платёж не выполнялся).')
        else:
            messages.warning(request, 'Статус оплаты уже изменён.')
        return redirect('bookings:detail', pk=booking.pk)

    return render(request, 'bookings/booking_payment.html', {'booking': booking})


@login_required
def my_bookings_view(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related('camp')
        .prefetch_related('extra_lines')
        .order_by('-created_at')
    )
    return render(request, 'bookings/my_bookings.html', {'bookings': bookings})


@login_required
@require_POST
def cancel_booking_view(request, pk):
    updated = (
        Booking.objects.filter(
            pk=pk,
            user=request.user,
            status__in=(Booking.Status.PENDING, Booking.Status.CONFIRMED),
        ).update(status=Booking.Status.CANCELED)
    )
    if updated:
        messages.success(request, 'Бронирование отменено.')
    else:
        messages.error(request, 'Нельзя отменить это бронирование.')
    return redirect('bookings:my_bookings')
