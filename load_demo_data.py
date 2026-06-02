"""
Скрипт для загрузки демо-данных SmartGreenhouse.
Создаёт пользователей, установки, растения, режимы, назначения, оценки, и историю датчиков.

Использование: python manage.py shell < load_demo_data.py
"""
import os
import sys
import django
import random
import math
from datetime import timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.utils import timezone
from accounts.models import CustomUser
from greenhouse.models import HydroponicUnit, Plant, SensorReading
from modes.models import OperationMode, ModeAssignment, ModeEvaluation

print("🌿 Загрузка демо-данных SmartGreenhouse...")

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
    print("  ✅ Администратор создан: admin / admin123")
else:
    print("  ℹ️ Администратор уже существует")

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
    print("  ✅ Пользователь создан: user / user123")
else:
    print("  ℹ️ Пользователь уже существует")

# --- Режимы работы ---
modes_data = [
    {
        'name': 'Проращивание',
        'description': 'Режим для начальной стадии роста. Мягкие условия, частый полив, низкая интенсивность света.',
        'target_temp_min': 20.0, 'target_temp_max': 25.0,
        'target_humidity_min': 70.0, 'target_humidity_max': 90.0,
        'target_ph_min': 5.8, 'target_ph_max': 6.5,
        'watering_interval': 30, 'light_hours': 18,
        'is_system_default': True,
    },
    {
        'name': 'Вегетация',
        'description': 'Основной режим активного роста. Оптимальный баланс параметров для набора зелёной массы.',
        'target_temp_min': 20.0, 'target_temp_max': 28.0,
        'target_humidity_min': 55.0, 'target_humidity_max': 75.0,
        'target_ph_min': 5.5, 'target_ph_max': 6.5,
        'watering_interval': 45, 'light_hours': 16,
        'is_system_default': True,
    },
    {
        'name': 'Цветение',
        'description': 'Режим для стадии цветения и плодоношения. Увеличенный интервал полива, сниженная влажность.',
        'target_temp_min': 22.0, 'target_temp_max': 30.0,
        'target_humidity_min': 45.0, 'target_humidity_max': 65.0,
        'target_ph_min': 5.5, 'target_ph_max': 6.0,
        'watering_interval': 60, 'light_hours': 12,
        'is_system_default': True,
    },
    {
        'name': 'Ночной',
        'description': 'Режим для ночного цикла. Минимальное освещение, пониженная температура, редкий полив.',
        'target_temp_min': 16.0, 'target_temp_max': 20.0,
        'target_humidity_min': 60.0, 'target_humidity_max': 80.0,
        'target_ph_min': 5.5, 'target_ph_max': 6.5,
        'watering_interval': 90, 'light_hours': 0,
        'is_system_default': True,
    },
]

modes = []
for m_data in modes_data:
    mode, created = OperationMode.objects.get_or_create(
        name=m_data['name'],
        defaults=m_data
    )
    modes.append(mode)
    if created:
        print(f"  ✅ Режим создан: {mode.name}")

# --- Установки ---
units_data = [
    {
        'name': 'Кухонная микрозелень №1',
        'description': 'Компактная установка NFT для выращивания микрозелени на кухне. 4 лотка.',
        'location': 'Кухня, подоконник',
        'unit_type': 'nft',
    },
    {
        'name': 'Тепличный стеллаж №2',
        'description': 'Многоярусная DWC-система на 3 яруса для теплицы. Автоматический долив.',
        'location': 'Теплица, секция B',
        'unit_type': 'dwc',
    },
    {
        'name': 'Экспериментальная NFT №3',
        'description': 'Экспериментальная установка для тестирования новых сортов и режимов.',
        'location': 'Лаборатория',
        'unit_type': 'nft',
    },
]

units = []
for u_data in units_data:
    unit, created = HydroponicUnit.objects.get_or_create(
        name=u_data['name'],
        defaults={**u_data, 'created_by': admin_user, 'is_active': True}
    )
    units.append(unit)
    if created:
        print(f"  ✅ Установка создана: {unit.name}")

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
        unit=p_data['unit'],
        name=p_data['name'],
        defaults={
            **p_data,
            'planted_date': timezone.now().date() - timedelta(days=days),
        }
    )
    plants.append(plant)
    if created:
        print(f"  ✅ Растение создано: {plant.name} ({plant.variety})")

# --- Назначения режимов ---
assignments = []
for i, unit in enumerate(units):
    mode = modes[i % len(modes)]  # Разные режимы для разных установок
    assignment, created = ModeAssignment.objects.get_or_create(
        unit=unit,
        ended_at=None,
        defaults={
            'mode': mode,
            'assigned_by': user,
        }
    )
    assignments.append(assignment)
    if created:
        print(f"  ✅ Режим '{mode.name}' назначен на '{unit.name}'")

# --- История датчиков (30 дней) ---
if SensorReading.objects.count() < 100:
    print("  ⏳ Генерация истории датчиков (30 дней)...")
    now = timezone.now()
    readings_to_create = []

    for unit in units:
        for day_offset in range(30, 0, -1):
            # 6 замеров в день (каждые 4 часа)
            for hour in [2, 6, 10, 14, 18, 22]:
                timestamp = now - timedelta(days=day_offset, hours=random.randint(0, 1))
                timestamp = timestamp.replace(hour=hour, minute=random.randint(0, 59))

                t = (30 - day_offset) * 0.3 + hour * 0.1
                temp = 22.0 + math.sin(t) * 2.5 + random.gauss(0, 0.5)
                humidity = 62.0 + math.sin(t * 0.7) * 8 + random.gauss(0, 1.5)
                ph = 6.1 + math.sin(t * 0.3) * 0.4 + random.gauss(0, 0.08)

                readings_to_create.append(SensorReading(
                    unit=unit,
                    timestamp=timestamp,
                    temperature=round(temp, 1),
                    humidity=round(max(20, min(95, humidity)), 1),
                    ph_level=round(max(4.0, min(8.0, ph)), 2),
                    ec_level=round(1.4 + random.gauss(0, 0.15), 2),
                    water_level=round(max(30, min(100, 80 + random.gauss(0, 8))), 1),
                    light_intensity=round(max(0, 5000 + random.gauss(0, 500)), 0),
                    source='simulator',
                ))

    SensorReading.objects.bulk_create(readings_to_create, batch_size=200)
    print(f"  ✅ Создано {len(readings_to_create)} записей датчиков")
else:
    print("  ℹ️ История датчиков уже существует")

# --- Оценки эффективности ---
if ModeEvaluation.objects.count() < 5:
    print("  ⏳ Создание оценок эффективности...")
    evaluations_data = [
        {'plant': plants[0], 'rating': 9, 'health': 'healthy', 'comment': 'Отличный рост, листья насыщенного цвета.', 'days_ago': 2},
        {'plant': plants[1], 'rating': 8, 'health': 'healthy', 'comment': 'Хороший рост, аромат сильный.', 'days_ago': 3},
        {'plant': plants[2], 'rating': 4, 'health': 'warning', 'comment': 'Желтеют нижние листья. Возможно, нужно снизить EC.', 'days_ago': 5},
        {'plant': plants[3], 'rating': 7, 'health': 'healthy', 'comment': 'Нормальный темп роста.', 'days_ago': 4},
        {'plant': plants[4], 'rating': 6, 'health': 'healthy', 'comment': 'Только взошла, пока рано оценивать.', 'days_ago': 1},
        {'plant': plants[0], 'rating': 8, 'health': 'healthy', 'comment': 'Продолжает расти хорошо.', 'days_ago': 7},
        {'plant': plants[2], 'rating': 5, 'health': 'warning', 'comment': 'Листья всё ещё желтоватые, скорректировал pH.', 'days_ago': 10},
    ]

    for ev in evaluations_data:
        # Find the assignment for this plant's unit
        assignment = ModeAssignment.objects.filter(unit=ev['plant'].unit).first()
        if assignment:
            ModeEvaluation.objects.create(
                assignment=assignment,
                evaluator=user,
                plant=ev['plant'],
                rating=ev['rating'],
                plant_health=ev['health'],
                comment=ev['comment'],
            )
    print(f"  ✅ Создано {len(evaluations_data)} оценок")

print("\n🎉 Демо-данные успешно загружены!")
print("   Администратор: admin / admin123")
print("   Пользователь:  user  / user123")
