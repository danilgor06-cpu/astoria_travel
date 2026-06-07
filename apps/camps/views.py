from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_GET, require_http_methods

from apps.bookings.models import Booking
from apps.bookings.services import camp_dates_conflict

from .forms import ReviewForm
from .models import Camp, CampExtraService, CampImage, Review


def _camp_queryset():
    return Camp.objects.select_related('owner').prefetch_related(
        Prefetch(
            'images',
            queryset=CampImage.objects.order_by('-is_main', 'pk'),
        ),
        'amenities',
    ).all()


def filtered_camps_queryset(params):
    qs = _camp_queryset()

    search = (params.get('search') or '').strip()
    if search:
        qs = qs.filter(
            Q(name__icontains=search) | Q(description__icontains=search)
        )

    camp_types = params.getlist('camp_type')
    if camp_types:
        qs = qs.filter(camp_type__in=camp_types)

    amenity_ids = params.getlist('amenities')
    for raw in amenity_ids:
        if str(raw).isdigit():
            qs = qs.filter(amenities__id=int(raw))
    if amenity_ids:
        qs = qs.distinct()

    try:
        if params.get('price_min') not in (None, ''):
            qs = qs.filter(price_per_night__gte=Decimal(str(params.get('price_min'))))
        if params.get('price_max') not in (None, ''):
            qs = qs.filter(price_per_night__lte=Decimal(str(params.get('price_max'))))
    except (InvalidOperation, ValueError, TypeError):
        pass

    return qs.order_by('-rating', 'name')


def _serialize_marker(camp, request):
    return {
        'id': camp.pk,
        'name': camp.name,
        'lat': camp.latitude,
        'lng': camp.longitude,
        'price': str(camp.price_per_night),
        'camp_type': camp.camp_type,
        'detail_url': request.build_absolute_uri(
            reverse('camps:detail', args=[camp.pk])
        ),
    }


def _serialize_camp_card(camp, request):
    first = camp.images.first()
    image_url = ''
    if first and first.image:
        image_url = request.build_absolute_uri(first.image.url)
    return {
        'id': camp.pk,
        'name': camp.name,
        'rating': camp.rating,
        'price': str(camp.price_per_night),
        'camp_type': camp.camp_type,
        'image_url': image_url,
        'amenities': [
            {'id': a.pk, 'name': a.name, 'icon': a.icon}
            for a in camp.amenities.all()
        ],
        'detail_url': request.build_absolute_uri(
            reverse('camps:detail', args=[camp.pk])
        ),
    }


@require_GET
def api_camps_filter(request):
    camp_list = list(filtered_camps_queryset(request.GET))
    markers = [_serialize_marker(c, request) for c in camp_list]

    paginator = Paginator(camp_list, 10)
    page_num = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_num)
    camps = [_serialize_camp_card(c, request) for c in page_obj.object_list]

    return JsonResponse(
        {
            'markers': markers,
            'camps': camps,
            'page': page_obj.number,
            'total_pages': paginator.num_pages,
            'total_count': paginator.count,
            'has_next': page_obj.has_next(),
        }
    )


def _user_can_review_camp(user, camp):
    if not user.is_authenticated:
        return False
    if Review.objects.filter(camp=camp, user=user).exists():
        return False
    return Booking.objects.filter(
        user=user,
        camp=camp,
        status__in=(Booking.Status.CONFIRMED, Booking.Status.COMPLETED),
    ).exists()


@require_http_methods(['GET', 'POST'])
def camp_detail_view(request, pk):
    camp = get_object_or_404(
        Camp.objects.annotate(review_count=Count('reviews', distinct=True))
        .select_related('owner')
        .prefetch_related(
            Prefetch(
                'images',
                queryset=CampImage.objects.order_by('-is_main', 'pk'),
            ),
            Prefetch(
                'extra_services',
                queryset=CampExtraService.objects.filter(is_active=True).order_by(
                    'sort_order', 'pk'
                ),
            ),
            'amenities',
        ),
        pk=pk,
    )
    reviews = camp.reviews.select_related('user').order_by('-created_at')
    can_review = _user_can_review_camp(request.user, camp)
    review_form = None

    if request.method == 'POST' and request.POST.get('submit_review'):
        if not request.user.is_authenticated:
            return redirect(
                f"{reverse('accounts:login')}?next={request.path}"
            )
        if not can_review:
            messages.error(request, 'Вы не можете оставить отзыв к этому объекту.')
            return redirect('camps:detail', pk=pk)
        review_form = ReviewForm(request.POST)
        if review_form.is_valid():
            rev = review_form.save(commit=False)
            rev.camp = camp
            rev.user = request.user
            rev.save()
            messages.success(request, 'Отзыв опубликован.')
            return redirect('camps:detail', pk=pk)
        messages.error(request, 'Проверьте поля отзыва.')
    elif can_review:
        review_form = ReviewForm()

    context = {
        'camp': camp,
        'reviews': reviews,
        'review_count': camp.review_count,
        'can_review': can_review,
        'review_form': review_form,
        'api_availability_url': reverse(
            'api_check_availability', kwargs={'camp_id': camp.pk}
        ),
    }
    return render(request, 'camps/camp_detail.html', context)


@require_GET
def api_check_availability(request, camp_id):
    get_object_or_404(Camp, pk=camp_id)
    check_in_raw = request.GET.get('check_in')
    check_out_raw = request.GET.get('check_out')
    d_in = parse_date(check_in_raw or '')
    d_out = parse_date(check_out_raw or '')
    if not d_in or not d_out:
        return JsonResponse(
            {'available': False, 'error': 'invalid_dates'},
            status=400,
        )
    today = timezone.now().date()
    if d_in < today or d_out <= d_in:
        return JsonResponse(
            {
                'available': False,
                'error': 'invalid_range',
                'message': 'Выберите корректные даты.',
            }
        )
    if camp_dates_conflict(camp_id, d_in, d_out):
        return JsonResponse({'available': False, 'message': 'Эти даты заняты.'})
    return JsonResponse({'available': True})
