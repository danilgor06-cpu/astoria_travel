import calendar
import json
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_POST

from apps.bookings.models import Booking
from apps.camps.models import Camp, CampDayOverride, CampImage

from .decorators import owner_required
from .forms import OwnerCampForm


def _owner_camps_qs(user):
    return Camp.objects.filter(owner=user)


def _booked_nights_in_window(camps, start, end):
    total = 0
    for camp in camps:
        for b in camp.bookings.exclude(status=Booking.Status.CANCELED):
            lo = max(b.check_in_date, start)
            hi = min(b.check_out_date, end)
            if lo < hi:
                total += (hi - lo).days
    return total


@owner_required
def owner_dashboard_view(request):
    camps = list(_owner_camps_qs(request.user).prefetch_related('bookings'))
    n_camps = len(camps)
    all_bookings = Booking.objects.filter(camp__owner=request.user).select_related(
        'camp'
    )
    total_bookings = all_bookings.count()
    pending_bookings = all_bookings.filter(status=Booking.Status.PENDING).count()

    today = date.today()
    window_end = today + timedelta(days=30)
    booked_nights = _booked_nights_in_window(camps, today, window_end)
    capacity = n_camps * 30
    occupancy_pct = min(100, round(100 * booked_nights / capacity)) if capacity else 0

    return render(
        request,
        'owner/dashboard.html',
        {
            'camps_count': n_camps,
            'total_bookings': total_bookings,
            'pending_bookings': pending_bookings,
            'occupancy_pct': occupancy_pct,
            'booked_nights_30d': booked_nights,
        },
    )


@owner_required
def owner_camps_list_view(request):
    camps = _owner_camps_qs(request.user).annotate(
        active_bookings=Count(
            'bookings',
            filter=~Q(bookings__status=Booking.Status.CANCELED),
        )
    )
    return render(request, 'owner/camps_list.html', {'camps': camps})


@owner_required
def owner_camp_create_view(request):
    if request.method == 'POST':
        form = OwnerCampForm(request.POST)
        if form.is_valid():
            camp = form.save(commit=False)
            camp.owner = request.user
            camp.save()
            files = request.FILES.getlist('photos')
            for i, f in enumerate(files):
                CampImage.objects.create(
                    camp=camp,
                    image=f,
                    is_main=(i == 0),
                )
            messages.success(request, 'Объект создан.')
            return redirect('owner:camps_list')
        messages.error(request, 'Исправьте ошибки в форме объекта.')
    else:
        form = OwnerCampForm()
    return render(
        request,
        'owner/camp_form.html',
        {'form': form, 'camp': None, 'title': 'Новый объект'},
    )


@owner_required
def owner_camp_edit_view(request, pk):
    camp = get_object_or_404(
        Camp.objects.prefetch_related('images'),
        pk=pk,
        owner=request.user,
    )
    if request.method == 'POST':
        form = OwnerCampForm(request.POST, instance=camp)
        if form.is_valid():
            form.save()
            files = request.FILES.getlist('photos')
            has_main = camp.images.filter(is_main=True).exists()
            for i, f in enumerate(files):
                CampImage.objects.create(
                    camp=camp,
                    image=f,
                    is_main=(not has_main and i == 0),
                )
            messages.success(request, 'Изменения сохранены.')
            return redirect('owner:camps_list')
        messages.error(request, 'Исправьте ошибки в форме объекта.')
    else:
        form = OwnerCampForm(instance=camp)
    return render(
        request,
        'owner/camp_form.html',
        {'form': form, 'camp': camp, 'title': 'Редактирование'},
    )


@owner_required
def owner_camp_delete_view(request, pk):
    camp = get_object_or_404(Camp, pk=pk, owner=request.user)
    if request.method == 'POST':
        camp.delete()
        messages.success(request, 'Объект удалён.')
        return redirect('owner:camps_list')
    return render(request, 'owner/camp_confirm_delete.html', {'camp': camp})


@owner_required
def owner_bookings_list_view(request):
    bookings = (
        Booking.objects.filter(camp__owner=request.user)
        .select_related('camp', 'user')
        .prefetch_related('extra_lines')
        .order_by('-created_at')
    )
    return render(request, 'owner/bookings_list.html', {'bookings': bookings})


@owner_required
@require_POST
def owner_booking_update_status_view(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related('camp'),
        pk=pk,
        camp__owner=request.user,
    )
    action = request.POST.get('action')
    if action == 'confirm':
        updated = Booking.objects.filter(
            pk=booking.pk,
            status=Booking.Status.PENDING,
        ).update(status=Booking.Status.CONFIRMED)
        if updated:
            messages.success(request, 'Бронирование подтверждено.')
        else:
            messages.error(request, 'Нельзя подтвердить эту бронь.')
    elif action == 'reject':
        Booking.objects.filter(pk=booking.pk).exclude(
            status=Booking.Status.CANCELED
        ).update(status=Booking.Status.CANCELED)
        messages.warning(request, 'Бронирование отклонено (отменено).')
    else:
        messages.error(request, 'Неверное действие.')
    return redirect('owner:bookings_list')


@owner_required
def owner_calendar_view(request):
    camps = _owner_camps_qs(request.user).order_by('name')
    if not camps.exists():
        return render(
            request,
            'owner/calendar.html',
            {'camps': camps, 'camp': None, 'year': None, 'month': None},
        )
    camp_id = request.GET.get('camp')
    camp = None
    if camp_id and camp_id.isdigit():
        camp = get_object_or_404(Camp, pk=int(camp_id), owner=request.user)
    if camp is None:
        camp = camps.first()
    now = timezone.localdate()
    try:
        year = int(request.GET.get('year', now.year))
        month = int(request.GET.get('month', now.month))
    except (TypeError, ValueError):
        year, month = now.year, now.month
    month = max(1, min(12, month))
    if month == 1:
        prev_year, prev_month = year - 1, 12
    else:
        prev_year, prev_month = year, month - 1
    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1
    return render(
        request,
        'owner/calendar.html',
        {
            'camps': camps,
            'camp': camp,
            'year': year,
            'month': month,
            'prev_year': prev_year,
            'prev_month': prev_month,
            'next_year': next_year,
            'next_month': next_month,
        },
    )


@owner_required
@require_GET
def owner_calendar_api_view(request, camp_id):
    camp = get_object_or_404(Camp, pk=camp_id, owner=request.user)
    try:
        year = int(request.GET.get('year', timezone.localdate().year))
        month = int(request.GET.get('month', timezone.localdate().month))
    except (TypeError, ValueError):
        return JsonResponse({'error': 'bad month'}, status=400)
    month = max(1, min(12, month))
    last = calendar.monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, last)

    overrides = {
        o.date: o
        for o in CampDayOverride.objects.filter(camp=camp, date__gte=start, date__lte=end)
    }
    bookings = camp.bookings.exclude(status=Booking.Status.CANCELED)

    days = {}
    for day in range(1, last + 1):
        d = date(year, month, day)
        has_booking = bookings.filter(
            check_in_date__lte=d,
            check_out_date__gt=d,
        ).exists()
        ov = overrides.get(d)
        blocked = bool(ov and ov.is_blocked)
        special = None
        if ov and ov.special_price is not None:
            special = str(ov.special_price)
        days[d.isoformat()] = {
            'has_booking': has_booking,
            'blocked': blocked,
            'special_price': special,
        }
    return JsonResponse({'days': days})


@owner_required
@require_POST
def owner_calendar_day_view(request, camp_id):
    camp = get_object_or_404(Camp, pk=camp_id, owner=request.user)
    if request.content_type and 'application/json' in request.content_type:
        try:
            data = json.loads(request.body.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            data = {}
    else:
        data = request.POST

    action = data.get('action')
    d = parse_date(str(data.get('date', '')))
    if not d:
        return JsonResponse({'ok': False, 'error': 'invalid_date'}, status=400)

    ov = CampDayOverride.objects.filter(camp=camp, date=d).first()

    if action == 'toggle_block':
        if ov is None:
            CampDayOverride.objects.create(camp=camp, date=d, is_blocked=True)
        elif ov.is_blocked:
            ov.is_blocked = False
            if ov.special_price is None:
                ov.delete()
            else:
                ov.save()
        else:
            ov.is_blocked = True
            ov.save()
        return JsonResponse({'ok': True})

    if action == 'set_price':
        raw = data.get('special_price')
        try:
            price = Decimal(str(raw))
        except (InvalidOperation, TypeError, ValueError):
            return JsonResponse({'ok': False, 'error': 'bad_price'}, status=400)
        if price < 0:
            return JsonResponse({'ok': False, 'error': 'bad_price'}, status=400)
        if ov is None:
            CampDayOverride.objects.create(
                camp=camp,
                date=d,
                is_blocked=False,
                special_price=price,
            )
        else:
            ov.special_price = price
            ov.is_blocked = False
            ov.save()
        return JsonResponse({'ok': True})

    if action == 'clear_price':
        if ov:
            ov.special_price = None
            if ov.is_blocked:
                ov.save()
            else:
                ov.delete()
        return JsonResponse({'ok': True})

    return JsonResponse({'ok': False, 'error': 'bad_action'}, status=400)
