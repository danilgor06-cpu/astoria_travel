import json

from django.core.paginator import Paginator
from django.db.models import Max, Min
from django.shortcuts import render
from django.urls import reverse

from apps.camps.models import Amenity, Camp
from apps.camps.views import (
    _serialize_camp_card,
    _serialize_marker,
    filtered_camps_queryset,
)
from apps.news.models import NewsArticle


def home_view(request):
    camp_list = list(filtered_camps_queryset(request.GET))
    paginator = Paginator(camp_list, 12)
    page_obj = paginator.get_page(request.GET.get('page') or 1)
    news_list = list(
        NewsArticle.objects.filter(is_published=True).order_by('-published_at')[:6]
    )
    return render(
        request,
        'home.html',
        {
            'page_obj': page_obj,
            'camps': page_obj.object_list,
            'news_list': news_list,
        },
    )


def catalog_view(request):
    camp_list = list(filtered_camps_queryset(request.GET))
    paginator = Paginator(camp_list, 18)
    page_obj = paginator.get_page(request.GET.get('page') or 1)
    return render(
        request,
        'catalog.html',
        {
            'page_obj': page_obj,
            'camps': page_obj.object_list,
            'query': (request.GET.get('search') or '').strip(),
        },
    )


def map_view(request):
    agg = Camp.objects.aggregate(
        pmin=Min('price_per_night'),
        pmax=Max('price_per_night'),
    )
    pmin = float(agg['pmin'] or 0)
    pmax = float(agg['pmax'] or 0)
    if pmax <= pmin:
        pmax = pmin + 1000

    amenities = list(Amenity.objects.order_by('name').values('id', 'name', 'icon'))
    camp_types = [
        {'value': value, 'label': label} for value, label in Camp.CampType.choices
    ]

    camp_list = list(filtered_camps_queryset(request.GET))
    markers = [_serialize_marker(c, request) for c in camp_list]
    paginator = Paginator(camp_list, 10)
    page_obj = paginator.get_page(1)
    camps = [_serialize_camp_card(c, request) for c in page_obj.object_list]

    page_config = {
        'api_url': reverse('api_camps_filter'),
        'initial_markers': markers,
        'initial_camps': camps,
        'page': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_count': paginator.count,
        'has_next': page_obj.has_next(),
        'price_bounds': {'min': pmin, 'max': pmax},
    }

    context = {
        'amenities': amenities,
        'camp_types': camp_types,
        'price_min_default': pmin,
        'price_max_default': pmax,
        'page_config_json': json.dumps(page_config),
    }
    return render(request, 'maps/map.html', context)
