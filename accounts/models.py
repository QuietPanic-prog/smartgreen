from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Расширенная модель пользователя системы SmartGreenhouse."""

    ROLE_CHOICES = [
        ('admin', 'Администратор'),
        ('user', 'Пользователь'),
    ]

    role = models.CharField('Роль', max_length=10, choices=ROLE_CHOICES, default='user')
    patronymic = models.CharField('Отчество', max_length=100, blank=True)
    phone = models.CharField('Телефон', max_length=20, blank=True)
    email_notifications = models.BooleanField('Email-уведомления', default=True)

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return f'{self.get_full_name()} ({self.get_role_display()})'

    def is_admin(self):
        """Проверяет, является ли пользователь администратором."""
        return self.role == 'admin'
