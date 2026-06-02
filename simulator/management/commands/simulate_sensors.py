import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from greenhouse.models import HydroponicUnit, SensorReading
from modes.models import ModeAssignment
from notifications.services import notify_sensor_alert
from simulator.generator import SensorDataGenerator


class Command(BaseCommand):
    help = 'Симулирует данные датчиков для указанной установки'

    def add_arguments(self, parser):
        parser.add_argument(
            '--unit-id', type=int, required=True,
            help='ID установки (HydroponicUnit)',
        )
        parser.add_argument(
            '--interval', type=int, default=10,
            help='Интервал между показаниями (сек), по умолчанию 10',
        )
        parser.add_argument(
            '--duration', type=int, default=300,
            help='Общая длительность симуляции (сек), по умолчанию 300',
        )
        parser.add_argument(
            '--scenario', type=str, default='normal',
            choices=SensorDataGenerator.SCENARIOS.keys(),
            help='Сценарий симуляции',
        )

    def handle(self, *args, **options):
        unit_id = options['unit_id']
        interval = options['interval']
        duration = options['duration']
        scenario = options['scenario']

        try:
            unit = HydroponicUnit.objects.get(pk=unit_id)
        except HydroponicUnit.DoesNotExist:
            self.stderr.write(self.style.ERROR(
                f'Установка с id={unit_id} не найдена.'
            ))
            return

        generator = SensorDataGenerator(scenario=scenario)
        scenario_label = SensorDataGenerator.SCENARIOS.get(scenario, scenario)

        self.stdout.write(self.style.SUCCESS(
            f'Запуск симуляции для «{unit.name}» '
            f'(сценарий: {scenario_label}, '
            f'интервал: {interval}с, '
            f'длительность: {duration}с)'
        ))

        start_time = time.time()
        reading_count = 0

        try:
            while (time.time() - start_time) < duration:
                data = generator.generate()

                # Сохраняем показание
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
                reading_count += 1

                # Вывод в консоль
                self.stdout.write(
                    f'[{reading_count}] '
                    f'T={data["temperature"]}°C  '
                    f'H={data["humidity"]}%  '
                    f'pH={data["ph_level"]}  '
                    f'EC={data["ec_level"]}  '
                    f'W={data["water_level"]}%  '
                    f'L={data["light_intensity"]}lux'
                )

                # Проверка пороговых значений из активного режима
                violations = self._check_thresholds(unit, data)
                if violations:
                    notify_sensor_alert(unit, reading, violations)
                    self.stdout.write(self.style.WARNING(
                        f'  ⚠ Нарушения: {", ".join(violations.keys())}'
                    ))

                time.sleep(interval)

        except KeyboardInterrupt:
            self.stdout.write('')  # новая строка после ^C

        elapsed = round(time.time() - start_time, 1)
        self.stdout.write(self.style.SUCCESS(
            f'\nСимуляция завершена. '
            f'Показаний: {reading_count}, '
            f'Время: {elapsed}с'
        ))

    def _check_thresholds(self, unit, data):
        """
        Сравнивает показания с порогами активного режима.
        Возвращает словарь нарушений.
        """
        violations = {}

        active_assignment = ModeAssignment.objects.filter(
            unit=unit, ended_at__isnull=True,
        ).select_related('mode').first()

        if not active_assignment:
            return violations

        mode = active_assignment.mode

        # Температура
        if data['temperature'] < mode.target_temp_min:
            violations['temperature'] = {
                'value': data['temperature'],
                'min': mode.target_temp_min,
            }
        elif data['temperature'] > mode.target_temp_max:
            violations['temperature'] = {
                'value': data['temperature'],
                'max': mode.target_temp_max,
            }

        # Влажность
        if data['humidity'] < mode.target_humidity_min:
            violations['humidity'] = {
                'value': data['humidity'],
                'min': mode.target_humidity_min,
            }
        elif data['humidity'] > mode.target_humidity_max:
            violations['humidity'] = {
                'value': data['humidity'],
                'max': mode.target_humidity_max,
            }

        # pH
        if data['ph_level'] < mode.target_ph_min:
            violations['ph_level'] = {
                'value': data['ph_level'],
                'min': mode.target_ph_min,
            }
        elif data['ph_level'] > mode.target_ph_max:
            violations['ph_level'] = {
                'value': data['ph_level'],
                'max': mode.target_ph_max,
            }

        return violations
