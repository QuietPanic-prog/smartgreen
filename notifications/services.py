import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail

from .models import Notification

logger = logging.getLogger(__name__)
User = get_user_model()


def send_notification(recipient_user, title, message, notification_type='system'):
    """
    Создаёт уведомление для пользователя.
    Если у пользователя включены email-уведомления — отправляет письмо.
    """
    notification = Notification.objects.create(
        recipient=recipient_user,
        title=title,
        message=message,
        notification_type=notification_type,
    )

    # Отправка email, если пользователь включил опцию
    if getattr(recipient_user, 'email_notifications', False) and recipient_user.email:
        try:
            send_mail(
                subject=title,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient_user.email],
                fail_silently=False,
            )
            notification.email_sent = True
            notification.save(update_fields=['email_sent'])
        except Exception as e:
            logger.error(
                'Ошибка отправки email пользователю %s: %s',
                recipient_user, e,
            )

    return notification


def notify_sensor_alert(unit, reading, violations_dict):
    """
    Отправляет уведомление всем пользователям о выходе показаний
    датчиков за допустимые пределы.

    violations_dict — словарь вида:
        {'temperature': {'value': 35, 'max': 28}, ...}
    """
    title = f'⚠️ Датчик: {unit.name}'

    lines = [f'Установка «{unit.name}» — показания за пределами нормы:']
    for param, info in violations_dict.items():
        value = info.get('value', '?')
        if 'min' in info:
            lines.append(f'  • {param}: {value} (мин. {info["min"]})')
        if 'max' in info:
            lines.append(f'  • {param}: {value} (макс. {info["max"]})')

    message = '\n'.join(lines)

    for user in User.objects.filter(is_active=True):
        send_notification(user, title, message, notification_type='sensor_alert')


def notify_mode_change(unit, old_mode_name, new_mode_name, changed_by):
    """
    Отправляет уведомление всем пользователям о смене режима
    на установке.
    """
    title = f'🔄 Смена режима: {unit.name}'
    message = (
        f'На установке «{unit.name}» изменён режим работы.\n'
        f'Старый режим: {old_mode_name}\n'
        f'Новый режим: {new_mode_name}\n'
        f'Изменено пользователем: {changed_by}'
    )

    for user in User.objects.filter(is_active=True):
        send_notification(user, title, message, notification_type='mode_change')
