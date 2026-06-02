import json
import logging

from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import HydroponicUnit, SensorReading

logger = logging.getLogger(__name__)


def _check_ranges_and_notify(reading, unit):
    """
    Проверяет, выходят ли показания за пределы целевых диапазонов
    активного режима. При отклонениях создаёт уведомление и
    отправляет email администратору.
    """
    active_assignment = unit.get_active_mode()
    if not active_assignment:
        return  # Нет активного режима — проверка не нужна

    mode = active_assignment.mode
    alerts = []

    # Температура
    if hasattr(mode, 'target_temp_min') and hasattr(mode, 'target_temp_max'):
        if reading.temperature < mode.target_temp_min:
            alerts.append(
                f'Температура {reading.temperature}°C ниже минимума {mode.target_temp_min}°C'
            )
        elif reading.temperature > mode.target_temp_max:
            alerts.append(
                f'Температура {reading.temperature}°C выше максимума {mode.target_temp_max}°C'
            )

    # Влажность
    if hasattr(mode, 'target_humidity_min') and hasattr(mode, 'target_humidity_max'):
        if reading.humidity < mode.target_humidity_min:
            alerts.append(
                f'Влажность {reading.humidity}% ниже минимума {mode.target_humidity_min}%'
            )
        elif reading.humidity > mode.target_humidity_max:
            alerts.append(
                f'Влажность {reading.humidity}% выше максимума {mode.target_humidity_max}%'
            )

    # pH
    if hasattr(mode, 'target_ph_min') and hasattr(mode, 'target_ph_max'):
        if reading.ph_level < mode.target_ph_min:
            alerts.append(
                f'pH {reading.ph_level} ниже минимума {mode.target_ph_min}'
            )
        elif reading.ph_level > mode.target_ph_max:
            alerts.append(
                f'pH {reading.ph_level} выше максимума {mode.target_ph_max}'
            )

    # EC
    if hasattr(mode, 'target_ec_min') and hasattr(mode, 'target_ec_max'):
        if reading.ec_level < mode.target_ec_min:
            alerts.append(
                f'EC {reading.ec_level} ниже минимума {mode.target_ec_min}'
            )
        elif reading.ec_level > mode.target_ec_max:
            alerts.append(
                f'EC {reading.ec_level} выше максимума {mode.target_ec_max}'
            )

    if not alerts:
        return

    # Формируем уведомление
    alert_message = (
        f'Установка «{unit.name}» — отклонения от режима «{mode.name}»:\n'
        + '\n'.join(f'  • {a}' for a in alerts)
    )

    # Создаём запись в таблице уведомлений
    try:
        from notifications.models import Notification
        from accounts.models import CustomUser
        recipient = unit.created_by
        if not recipient:
            recipient = CustomUser.objects.filter(role='admin').first() or CustomUser.objects.first()
        if recipient:
            Notification.objects.create(
                recipient=recipient,
                notification_type='sensor_alert',
                title=f'Отклонение параметров: {unit.name}',
                message=alert_message,
            )
    except Exception as exc:
        logger.error('Не удалось создать уведомление: %s', exc)

    # Отправляем email (best-effort)
    try:
        admin_emails = getattr(settings, 'ALERT_EMAIL_RECIPIENTS', [])
        if admin_emails:
            send_mail(
                subject=f'[SmartGreenhouse] Отклонение параметров: {unit.name}',
                message=alert_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=admin_emails,
                fail_silently=True,
            )
    except Exception as exc:
        logger.error('Не удалось отправить email-уведомление: %s', exc)


@csrf_exempt
@require_POST
def receive_sensor_data(request):
    """
    Приём данных с датчиков (Arduino / симулятор).

    Ожидаемый JSON:
    {
        "unit_id": 1,
        "temperature": 22.5,
        "humidity": 65.0,
        "ph_level": 6.2,
        "ec_level": 1.4,        // необязательно
        "water_level": 85.0,    // необязательно
        "light_intensity": 5000, // необязательно
        "source": "arduino"      // необязательно, по умолчанию "simulator"
    }
    """
    # --- Парсинг JSON ---
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse(
            {'status': 'error', 'message': 'Некорректный JSON'},
            status=400,
        )

    # --- Валидация обязательных полей ---
    required_fields = ['unit_id', 'temperature', 'humidity', 'ph_level']
    missing = [f for f in required_fields if f not in data]
    if missing:
        return JsonResponse(
            {
                'status': 'error',
                'message': f'Отсутствуют обязательные поля: {", ".join(missing)}',
            },
            status=400,
        )

    # --- Поиск установки ---
    try:
        unit = HydroponicUnit.objects.get(pk=data['unit_id'])
    except HydroponicUnit.DoesNotExist:
        return JsonResponse(
            {'status': 'error', 'message': f'Установка с id={data["unit_id"]} не найдена'},
            status=404,
        )

    # --- Валидация числовых значений ---
    try:
        temperature = float(data['temperature'])
        humidity = float(data['humidity'])
        ph_level = float(data['ph_level'])
        ec_level = float(data.get('ec_level', 0))
        water_level = float(data.get('water_level', 100))
        light_intensity = float(data.get('light_intensity', 0))
    except (TypeError, ValueError):
        return JsonResponse(
            {'status': 'error', 'message': 'Числовые поля содержат некорректные значения'},
            status=400,
        )

    source = data.get('source', 'simulator')
    if source not in dict(SensorReading.SOURCE_CHOICES):
        source = 'simulator'

    # --- Создание записи показаний ---
    reading = SensorReading.objects.create(
        unit=unit,
        temperature=temperature,
        humidity=humidity,
        ph_level=ph_level,
        ec_level=ec_level,
        water_level=water_level,
        light_intensity=light_intensity,
        source=source,
    )

    # --- Проверка диапазонов и отправка уведомлений ---
    _check_ranges_and_notify(reading, unit)

    return JsonResponse({
        'status': 'ok',
        'message': 'Данные успешно сохранены',
        'reading_id': reading.id,
        'timestamp': reading.timestamp.isoformat(),
    }, status=201)
