from django.db import models
from django.conf import settings


class Notification(models.Model):
    TYPES = [
        ('sensor_alert', 'Предупреждение датчика'),
        ('mode_change', 'Смена режима'),
        ('evaluation', 'Новая оценка'),
        ('system', 'Системное'),
    ]
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name='Получатель',
    )
    title = models.CharField('Заголовок', max_length=300)
    message = models.TextField('Сообщение')
    notification_type = models.CharField(
        'Тип', max_length=15, choices=TYPES, default='system'
    )
    is_read = models.BooleanField('Прочитано', default=False)
    email_sent = models.BooleanField('Email отправлен', default=False)
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        verbose_name = 'Уведомление'
        verbose_name_plural = 'Уведомления'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} → {self.recipient}'
