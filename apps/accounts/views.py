from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from apps.bookings.models import Booking

from .forms import LoginForm, RegistrationForm, UserPasswordChangeForm, UserProfileForm


def guest_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return view_func(request, *args, **kwargs)

    return _wrapped


@guest_required
def register_view(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно. Добро пожаловать!')
            return redirect('accounts:profile')
        messages.error(request, 'Исправьте ошибки в форме регистрации.')
    else:
        form = RegistrationForm()
    return render(request, 'registration/register.html', {'form': form})


@guest_required
def login_view(request):
    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Вы вошли в аккаунт.')
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect('accounts:profile')
        messages.error(request, 'Неверный логин или пароль.')
    else:
        form = LoginForm(request)

    return render(
        request,
        'registration/login.html',
        {'form': form, 'next': next_url},
    )


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('home')


@login_required
def profile_view(request):
    bookings = (
        Booking.objects.filter(user=request.user)
        .select_related('camp')
        .prefetch_related('extra_lines', 'camp__images')
        .order_by('-created_at')[:6]
    )
    return render(
        request,
        'registration/profile.html',
        {
            'bookings': bookings,
        },
    )


@login_required
def profile_edit_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль успешно обновлён.')
            return redirect(reverse('accounts:profile'))
        messages.error(request, 'Не удалось сохранить профиль. Проверьте поля.')
    else:
        form = UserProfileForm(instance=request.user)
    return render(request, 'registration/profile_edit.html', {'form': form})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = UserPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, 'Пароль успешно изменён.')
            return redirect(reverse('accounts:profile'))
        messages.error(request, 'Пароль не изменён. Проверьте текущий пароль.')
    else:
        form = UserPasswordChangeForm(user=request.user)
    return render(request, 'registration/change_password.html', {'form': form})
