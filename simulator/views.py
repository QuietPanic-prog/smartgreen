import threading
import time
import logging

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST, require_GET
from django.views.generic import TemplateView

from accounts.decorators import role_required
from greenhouse.models import HydroponicUnit, SensorReading
from modes.models import ModeAssignment
from notifications.services import notify_sensor_alert
from .generator import SensorDataGenerator

logger = logging.getLogger(__name__)

# ── Хранилище запущенных потоков симуляции ────────────────────────
# Формат: {unit_id: {'thread': Thread, 'stop_event': Event, 'info': dict}}
_running_simulations: dict = {}
_lock = threading.Lock()


def _simulation_worker(unit_id, scenario, interval, duration, stop_event):
    """Фоновый поток генерации данных."""
    import django
    django.setup()

    from greenhouse.models import HydroponicUnit, SensorReading
    from modes.models import ModeAssignment
    from notifications.services import notify_sensor_alert

    try:
        unit = HydroponicUnit.objects.get(pk=unit_id)
    except HydroponicUnit.DoesNotExist:
        logger.error('Симуляция: установка id=%s не найдена', unit_id)
        return

    generator = SensorDataGenerator(scenario=scenario)
    start_time = time.time()
    count = 0

    while not stop_event.is_set() and (time.time() - start_time) < duration:
        data = generator.generate()

        reading = SensorReading.objects.create(
            unit=unit,
            temperature=data['temperature'],
            humidity=data['humidity'],
            ph_level=data['ph_level'],
            ec_level=data['ec_level'],
            water_level=data['water_level'],
            light_intensity=data['light_intensity'],
            source='simulator',
        )
        count += 1

        # Проверка порогов
        violations = _check_thresholds(unit, data)
        if violations:
            notify_sensor_alert(unit, reading, violations)

        stop_event.wait(timeout=interval)

    # Удаляем из словаря после завершения
    with _lock:
        _running_simulations.pop(unit_id, None)

    logger.info(
        'Симуляция для «%s» завершена: %d показаний за %.1f сек',
        unit.name, count, time.time() - start_time,
    )


def _check_thresholds(unit, data):
    """Проверяет показания на соответствие порогам активного режима."""
    violations = {}
    active = ModeAssignment.objects.filter(
        unit=unit, ended_at__isnull=True,
    ).select_related('mode').first()

    if not active:
        return violations

    mode = active.mode

    if data['temperature'] < mode.target_temp_min:
        violations['temperature'] = {'value': data['temperature'], 'min': mode.target_temp_min}
    elif data['temperature'] > mode.target_temp_max:
        violations['temperature'] = {'value': data['temperature'], 'max': mode.target_temp_max}

    if data['humidity'] < mode.target_humidity_min:
        violations['humidity'] = {'value': data['humidity'], 'min': mode.target_humidity_min}
    elif data['humidity'] > mode.target_humidity_max:
        violations['humidity'] = {'value': data['humidity'], 'max': mode.target_humidity_max}

    if data['ph_level'] < mode.target_ph_min:
        violations['ph_level'] = {'value': data['ph_level'], 'min': mode.target_ph_min}
    elif data['ph_level'] > mode.target_ph_max:
        violations['ph_level'] = {'value': data['ph_level'], 'max': mode.target_ph_max}

    return violations


# ── Views ────────────────────────────────────────────────────────


@method_decorator(role_required('admin'), name='dispatch')
class SimulatorControlView(LoginRequiredMixin, TemplateView):
    """Панель управления симулятором (только для администраторов)."""
    template_name = 'simulator/control_panel.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['units'] = HydroponicUnit.objects.filter(is_active=True)
        ctx['scenarios'] = SensorDataGenerator.SCENARIOS
        with _lock:
            ctx['running'] = {
                uid: info['info'] for uid, info in _running_simulations.items()
            }
        return ctx


@login_required
@role_required('admin')
@require_POST
def start_simulation_ajax(request):
    """Запускает симуляцию в фоновом потоке."""
    unit_id = request.POST.get('unit_id')
    scenario = request.POST.get('scenario', 'normal')
    interval = int(request.POST.get('interval', 10))
    duration = int(request.POST.get('duration', 300))

    if not unit_id:
        return JsonResponse({'error': 'unit_id обязателен'}, status=400)

    unit_id = int(unit_id)

    # Проверяем существование установки
    try:
        unit = HydroponicUnit.objects.get(pk=unit_id)
    except HydroponicUnit.DoesNotExist:
        return JsonResponse({'error': 'Установка не найдена'}, status=404)

    with _lock:
        if unit_id in _running_simulations:
            return JsonResponse(
                {'error': f'Симуляция для «{unit.name}» уже запущена'},
                status=409,
            )

        stop_event = threading.Event()
        thread = threading.Thread(
            target=_simulation_worker,
            args=(unit_id, scenario, interval, duration, stop_event),
            daemon=True,
            name=f'sim-{unit_id}',
        )

        info = {
            'unit_id': unit_id,
            'unit_name': unit.name,
            'scenario': scenario,
            'scenario_label': SensorDataGenerator.SCENARIOS.get(scenario, scenario),
            'interval': interval,
            'duration': duration,
            'started_at': time.time(),
        }

        _running_simulations[unit_id] = {
            'thread': thread,
            'stop_event': stop_event,
            'info': info,
        }
        thread.start()

    return JsonResponse({
        'status': 'started',
        'info': info,
    })


@login_required
@role_required('admin')
@require_POST
def stop_simulation_ajax(request):
    """Останавливает запущенную симуляцию."""
    unit_id = request.POST.get('unit_id')
    if not unit_id:
        return JsonResponse({'error': 'unit_id обязателен'}, status=400)

    unit_id = int(unit_id)

    with _lock:
        sim = _running_simulations.get(unit_id)
        if not sim:
            return JsonResponse(
                {'error': 'Симуляция не найдена или уже остановлена'},
                status=404,
            )
        sim['stop_event'].set()
        _running_simulations.pop(unit_id, None)

    return JsonResponse({'status': 'stopped', 'unit_id': unit_id})


@login_required
@require_GET
def simulation_status_ajax(request):
    """Возвращает JSON со статусом всех запущенных симуляций."""
    with _lock:
        running = {
            uid: info['info'] for uid, info in _running_simulations.items()
        }
    return JsonResponse({'running': running})
