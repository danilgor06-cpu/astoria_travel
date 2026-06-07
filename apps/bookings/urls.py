from django.urls import path

from . import views

app_name = 'bookings'

urlpatterns = [
    path('create/<int:camp_id>/', views.create_booking_view, name='create'),
    path('my/', views.my_bookings_view, name='my_bookings'),
    path('my/<int:pk>/', views.booking_detail_view, name='detail'),
    path('my/<int:pk>/pay/', views.booking_payment_view, name='payment'),
    path('<int:pk>/cancel/', views.cancel_booking_view, name='cancel'),
]
