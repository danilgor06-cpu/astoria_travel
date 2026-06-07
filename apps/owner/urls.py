from django.urls import path

from . import views

app_name = 'owner'

urlpatterns = [
    path('', views.owner_dashboard_view, name='dashboard'),
    path('camps/', views.owner_camps_list_view, name='camps_list'),
    path('camps/create/', views.owner_camp_create_view, name='camp_create'),
    path('camps/<int:pk>/edit/', views.owner_camp_edit_view, name='camp_edit'),
    path('camps/<int:pk>/delete/', views.owner_camp_delete_view, name='camp_delete'),
    path('bookings/', views.owner_bookings_list_view, name='bookings_list'),
    path(
        'bookings/<int:pk>/status/',
        views.owner_booking_update_status_view,
        name='booking_update_status',
    ),
    path('calendar/', views.owner_calendar_view, name='calendar'),
    path(
        'api/calendar/<int:camp_id>/',
        views.owner_calendar_api_view,
        name='calendar_api',
    ),
    path(
        'api/calendar/<int:camp_id>/day/',
        views.owner_calendar_day_view,
        name='calendar_day',
    ),
]
