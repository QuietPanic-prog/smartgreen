"""
Django management command для загрузки демо-данных.
Использование: python manage.py load_demo
"""
import random
import math
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import CustomUser
from greenhouse.models import HydroponicUnit, Plant, SensorReading
from modes.models import OperationMode, ModeAssignment, ModeEvaluation


class Command(BaseCommand):
    help = 'Load demo data for SmartGreenhouse'

    def handle(self, *args, **options):
        self.stdout.write('Loading demo data...')

        # --- Пользователи ---
        admin_user, created = CustomUser.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@smartgreen.local',
                'first_name': 'Алексей',
                'last_name': 'Петров',
                'patronymic': 'Иванович',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
                'email_notifications': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('  Admin created: admin / admin123'))

        user, created = CustomUser.objects.get_or_create(
            username='user',
            defaults={
                'email': 'user@smartgreen.local',
                'first_name': 'Иван',
                'last_name': 'Агрономов',
                'patronymic': 'Сергеевич',
                'role': 'user',
                'email_notifications': True,
            }
        )
        if created:
            user.set_password('user123')
            user.save()
            self.stdout.write(self.style.SUCCESS('  User created: user / user123'))

        # --- Режимы работы ---
        modes_data = [
            {
                'name': 'Проращивание',
                'description': 'Режим для начальной стадии роста.',
                'target_temp_min': 20.0, 'target_temp_max': 25.0,
                'target_humidity_min': 70.0, 'target_humidity_max': 90.0,
                'target_ph_min': 5.8, 'target_ph_max': 6.5,
                'watering_interval': 30, 'light_hours': 18,
                'is_system_default': True,
            },
            {
                'name': 'Вегетация',
                'description': 'Основной режим активного роста.',
                'target_temp_min': 20.0, 'target_temp_max': 28.0,
                'target_humidity_min': 55.0, 'target_humidity_max': 75.0,
                'target_ph_min': 5.5, 'target_ph_max': 6.5,
                'watering_interval': 45, 'light_hours': 16,
                'is_system_default': True,
            },
            {
                'name': 'Цветение',
                'description': 'Режим для стадии цветения и плодоношения.',
                'target_temp_min': 22.0, 'target_temp_max': 30.0,
                'target_humidity_min': 45.0, 'target_humidity_max': 65.0,
                'target_ph_min': 5.5, 'target_ph_max': 6.0,
                'watering_interval': 60, 'light_hours': 12,
                'is_system_default': True,
            },
            {
                'name': 'Ночной',
                'description': 'Ночной цикл: минимум света, пониженная температура.',
                'target_temp_min': 16.0, 'target_temp_max': 20.0,
                'target_humidity_min': 60.0, 'target_humidity_max': 80.0,
                'target_ph_min': 5.5, 'target_ph_max': 6.5,
                'watering_interval': 90, 'light_hours': 0,
                'is_system_default': True,
            },
        ]
        modes = []
        for m_data in modes_data:
            mode, created = OperationMode.objects.get_or_create(name=m_data['name'], defaults=m_data)
            modes.append(mode)
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Mode: {mode.name}'))

        # --- Установки ---
        units_data = [
            {'name': 'Кухонная микрозелень №1', 'description': 'Компактная NFT для микрозелени.', 'location': 'Кухня, подоконник', 'unit_type': 'nft'},
            {'name': 'Тепличный стеллаж №2', 'description': 'DWC-система на 3 яруса.', 'location': 'Теплица, секция B', 'unit_type': 'dwc'},
            {'name': 'Экспериментальная NFT №3', 'description': 'Для тестирования новых сортов.', 'location': 'Лаборатория', 'unit_type': 'nft'},
        ]
        units = []
        for u_data in units_data:
            unit, created = HydroponicUnit.objects.get_or_create(
                name=u_data['name'], defaults={**u_data, 'created_by': admin_user, 'is_active': True}
            )
            units.append(unit)
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Unit: {unit.name}'))

        # --- Растения ---
        plants_data = [
            {'unit': units[0], 'name': 'Базилик', 'variety': 'Лимонный', 'growth_stage': 'vegetative', 'health_status': 'healthy', 'days_ago': 21},
            {'unit': units[0], 'name': 'Мята', 'variety': 'Перечная', 'growth_stage': 'vegetative', 'health_status': 'healthy', 'days_ago': 18},
            {'unit': units[1], 'name': 'Томаты Черри', 'variety': 'Рассада', 'growth_stage': 'flowering', 'health_status': 'warning', 'days_ago': 45},
            {'unit': units[1], 'name': 'Салат', 'variety': 'Латук', 'growth_stage': 'vegetative', 'health_status': 'healthy', 'days_ago': 14},
            {'unit': units[2], 'name': 'Руккола', 'variety': 'Дикая', 'growth_stage': 'seedling', 'health_status': 'healthy', 'days_ago': 7},
        ]
        plants = []
        for p_data in plants_data:
            days = p_data.pop('days_ago')
            plant, created = Plant.objects.get_or_create(
                unit=p_data['unit'], name=p_data['name'],
                defaults={**p_data, 'planted_date': timezone.now().date() - timedelta(days=days)}
            )
            plants.append(plant)
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Plant: {plant.name} ({plant.variety})'))

        # --- Назначения режимов ---
        for i, unit in enumerate(units):
            mode = modes[i % len(modes)]
            assignment, created = ModeAssignment.objects.get_or_create(
                unit=unit, ended_at=None,
                defaults={'mode': mode, 'assigned_by': user}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Assigned: {mode.name} -> {unit.name}'))

        # --- История датчиков (30 дней) ---
        if SensorReading.objects.count() < 100:
            self.stdout.write('  Generating 30 days of sensor history...')
            now = timezone.now()
            readings = []
            for unit in units:
                for day_offset in range(30, 0, -1):
                    for hour in [2, 6, 10, 14, 18, 22]:
                        ts = now - timedelta(days=day_offset)
                        ts = ts.replace(hour=hour, minute=random.randint(0, 59))
                        t = (30 - day_offset) * 0.3 + hour * 0.1
                        readings.append(SensorReading(
                            unit=unit,
                            timestamp=ts,
                            temperature=round(22.0 + math.sin(t) * 2.5 + random.gauss(0, 0.5), 1),
                            humidity=round(max(20, min(95, 62.0 + math.sin(t * 0.7) * 8 + random.gauss(0, 1.5))), 1),
                            ph_level=round(max(4.0, min(8.0, 6.1 + math.sin(t * 0.3) * 0.4 + random.gauss(0, 0.08))), 2),
                            ec_level=round(1.4 + random.gauss(0, 0.15), 2),
                            water_level=round(max(30, min(100, 80 + random.gauss(0, 8))), 1),
                            light_intensity=round(max(0, 5000 + random.gauss(0, 500)), 0),
                            source='simulator',
                        ))
            SensorReading.objects.bulk_create(readings, batch_size=200)
            self.stdout.write(self.style.SUCCESS(f'  Created {len(readings)} sensor readings'))

        # --- Оценки эффективности ---
        if ModeEvaluation.objects.count() < 5:
            self.stdout.write('  Creating evaluations...')
            evals = [
                {'plant': plants[0], 'rating': 9, 'health': 'healthy', 'comment': 'Отличный рост, листья насыщенного цвета.'},
                {'plant': plants[1], 'rating': 8, 'health': 'healthy', 'comment': 'Хороший рост, аромат сильный.'},
                {'plant': plants[2], 'rating': 4, 'health': 'warning', 'comment': 'Желтеют нижние листья.'},
                {'plant': plants[3], 'rating': 7, 'health': 'healthy', 'comment': 'Нормальный темп роста.'},
                {'plant': plants[4], 'rating': 6, 'health': 'healthy', 'comment': 'Только взошла, рано оценивать.'},
            ]
            count = 0
            for ev in evals:
                assignment = ModeAssignment.objects.filter(unit=ev['plant'].unit).first()
                if assignment:
                    ModeEvaluation.objects.create(
                        assignment=assignment, evaluator=user, plant=ev['plant'],
                        rating=ev['rating'], plant_health=ev['health'], comment=ev['comment'],
                    )
                    count += 1
            self.stdout.write(self.style.SUCCESS(f'  Created {count} evaluations'))

        self.stdout.write(self.style.SUCCESS('\nDone! Login: admin/admin123 or user/user123'))
