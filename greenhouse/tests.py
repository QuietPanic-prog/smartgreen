from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import date, timedelta
import json

from accounts.models import CustomUser
from greenhouse.models import HydroponicUnit, Plant, SensorReading
from greenhouse.forms import HydroponicUnitForm, PlantForm
from modes.models import OperationMode, ModeAssignment
from notifications.models import Notification

class GreenhouseModelTests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='testuser',
            password='testpassword',
            role='user'
        )
        self.unit = HydroponicUnit.objects.create(
            name='Тестовая установка',
            location='Секция A',
            unit_type='nft',
            created_by=self.user
        )

    def test_unit_string_representation(self):
        self.assertEqual(str(self.unit), 'Тестовая установка')

    def test_get_latest_reading_empty(self):
        self.assertIsNone(self.unit.get_latest_reading())

    def test_get_latest_reading(self):
        reading1 = SensorReading.objects.create(
            unit=self.unit,
            temperature=22.0,
            humidity=60.0,
            ph_level=6.0,
            ec_level=1.2,
            water_level=90.0,
            light_intensity=4000,
            source='simulator'
        )
        # Убедимся, что возвращается последнее
        self.assertEqual(self.unit.get_latest_reading(), reading1)

    def test_get_active_mode_empty(self):
        self.assertIsNone(self.unit.get_active_mode())

    def test_get_active_mode(self):
        mode = OperationMode.objects.create(
            name='Тестовый режим',
            target_temp_min=20.0,
            target_temp_max=25.0,
            target_humidity_min=50.0,
            target_humidity_max=70.0,
            target_ph_min=5.5,
            target_ph_max=6.5
        )
        assignment = ModeAssignment.objects.create(
            unit=self.unit,
            mode=mode,
            assigned_by=self.user
        )
        active_assignment = self.unit.get_active_mode()
        self.assertIsNotNone(active_assignment)
        self.assertEqual(active_assignment.mode, mode)


class GreenhouseFormTests(TestCase):
    def test_hydroponic_unit_form_valid(self):
        form_data = {
            'name': 'Установка 1',
            'description': 'Описание установки',
            'location': 'Теплица 2',
            'unit_type': 'dwc',
            'is_active': True
        }
        form = HydroponicUnitForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_hydroponic_unit_form_invalid_empty_name(self):
        form_data = {
            'name': '',
            'location': 'Теплица 2',
            'unit_type': 'dwc',
        }
        form = HydroponicUnitForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)

    def test_plant_form_valid(self):
        form_data = {
            'name': 'Томат',
            'variety': 'Бычье сердце',
            'planted_date': date.today(),
            'growth_stage': 'seedling',
            'health_status': 'healthy',
            'notes': 'Без замечаний'
        }
        form = PlantForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_plant_form_invalid_future_date(self):
        future_date = date.today() + timedelta(days=1)
        form_data = {
            'name': 'Томат',
            'planted_date': future_date,
            'growth_stage': 'seedling',
            'health_status': 'healthy'
        }
        form = PlantForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('planted_date', form.errors)


class GreenhouseAPITests(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username='adminuser',
            password='testpassword',
            role='admin'
        )
        self.unit = HydroponicUnit.objects.create(
            name='Установка №1',
            location='Секция A',
            unit_type='nft',
            created_by=self.user
        )
        self.mode = OperationMode.objects.create(
            name='Тестовый режим',
            target_temp_min=20.0,
            target_temp_max=25.0,
            target_humidity_min=50.0,
            target_humidity_max=70.0,
            target_ph_min=5.5,
            target_ph_max=6.5
        )
        # Назначаем активный режим
        self.assignment = ModeAssignment.objects.create(
            unit=self.unit,
            mode=self.mode,
            assigned_by=self.user
        )
        self.client = Client()
        self.api_url = reverse('api:receive_sensor_data')

    def test_api_invalid_json(self):
        # Отправляем битый JSON
        response = self.client.post(
            self.api_url,
            data="invalid-json-content",
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data['status'], 'error')
        self.assertEqual(data['message'], 'Некорректный JSON')

    def test_api_missing_fields(self):
        # Отсутствуют обязательные поля temperature и ph_level
        payload = {
            'unit_id': self.unit.id,
            'humidity': 60.0
        }
        response = self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data['status'], 'error')
        self.assertTrue('Отсутствуют обязательные поля' in data['message'])

    def test_api_unit_not_found(self):
        # Несуществующий unit_id
        payload = {
            'unit_id': 9999,
            'temperature': 22.0,
            'humidity': 60.0,
            'ph_level': 6.0
        }
        response = self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data['status'], 'error')
        self.assertTrue('не найдена' in data['message'])

    def test_api_invalid_float(self):
        # Поля не конвертируются во float
        payload = {
            'unit_id': self.unit.id,
            'temperature': 'горячо',
            'humidity': 60.0,
            'ph_level': 6.0
        }
        response = self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data['status'], 'error')
        self.assertEqual(data['message'], 'Числовые поля содержат некорректные значения')

    def test_api_success_within_range(self):
        # Все параметры в норме
        payload = {
            'unit_id': self.unit.id,
            'temperature': 22.5,
            'humidity': 60.0,
            'ph_level': 6.0,
            'ec_level': 1.2,
            'water_level': 95.0,
            'light_intensity': 5000,
            'source': 'arduino'
        }
        response = self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['message'], 'Данные успешно сохранены')
        
        # Проверяем, что запись создана в БД
        reading = SensorReading.objects.get(id=data['reading_id'])
        self.assertEqual(reading.temperature, 22.5)
        self.assertEqual(reading.source, 'arduino')
        
        # Проверяем, что уведомлений нет
        self.assertEqual(Notification.objects.count(), 0)

    def test_api_success_out_of_range_alert(self):
        # Параметры выходят за рамки: температура 30.0 (max 25.0), pH 5.0 (min 5.5)
        payload = {
            'unit_id': self.unit.id,
            'temperature': 30.0,
            'humidity': 60.0,
            'ph_level': 5.0,
            'source': 'arduino'
        }
        response = self.client.post(
            self.api_url,
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        
        # Убедимся, что создано уведомление о нарушении
        self.assertEqual(Notification.objects.count(), 1)
        notification = Notification.objects.first()
        self.assertEqual(notification.notification_type, 'sensor_alert')
        self.assertTrue('Температура 30.0°C выше максимума 25.0°C' in notification.message)
        self.assertTrue('pH 5.0 ниже минимума 5.5' in notification.message)
