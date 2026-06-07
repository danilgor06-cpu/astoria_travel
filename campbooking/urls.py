from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from apps.camps import views as camps_views
from apps.pages import views as pages_views
from campbooking import handlers

urlpatterns = [
    path('news/', include('apps.news.urls')),
    path('about/', pages_views.about, name='about'),
    path('how-it-works/', pages_views.how_it_works, name='how_it_works'),
    path('for-owners/', pages_views.for_owners, name='for_owners'),
    path('contacts/', pages_views.contacts, name='contacts'),
    path('faq/', pages_views.faq, name='faq'),
    path('', include('apps.maps.urls')),
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('camps/', include('apps.camps.urls')),
    path('booking/', include('apps.bookings.urls')),
    path('owner/', include('apps.owner.urls')),
    path(
        'api/camps/filter/',
        camps_views.api_camps_filter,
        name='api_camps_filter',
    ),
    path(
        'api/camps/<int:camp_id>/availability/',
        camps_views.api_check_availability,
        name='api_check_availability',
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = handlers.handler404
handler500 = handlers.handler500
