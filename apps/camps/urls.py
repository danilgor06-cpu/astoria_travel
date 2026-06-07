from django.urls import path

from . import views

app_name = 'camps'

urlpatterns = [
    path('<int:pk>/', views.camp_detail_view, name='detail'),
]
