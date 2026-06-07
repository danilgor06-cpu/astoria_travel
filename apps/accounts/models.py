from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    phone = models.CharField(
        'Телефон',
        max_length=20,
        blank=True,
        null=True,
        unique=True,
    )
    avatar = models.ImageField('Аватар', upload_to='avatars/', blank=True, null=True)
    is_owner = models.BooleanField('Владелец кемпинга', default=False)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.username
