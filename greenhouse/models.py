from django.db import models
from django.conf import settings


class HydroponicUnit(models.Model):
    """Объект гидропоники (установка)"""
    UNIT_TYPES = [
        ('nft', 'NFT (Nutrient Film Technique)'),
        ('dwc', 'DWC (Deep Water Culture)'),
        ('drip', 'Капельная система'),
        ('wick', 'Фитильная система'),
        ('aero', 'Аэропоника'),
    ]
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    location = models.CharField('Расположение', max_length=200)
    unit_type = models.CharField('Тип системы', max_length=10, choices=UNIT_TYPES, default='nft')
    is_active = models.BooleanField('Активна', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='units', verbose_name='Создатель'
    )

    class Meta:
        verbose_name = 'Объект гидропоники'
        verbose_name_plural = 'Объекты гидропоники'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_latest_reading(self):
        return self.sensor_readings.order_by('-timestamp').first()

    def get_active_mode(self):
        from modes.models import ModeAssignment
        return ModeAssignment.objects.filter(
            unit=self, ended_at__isnull=True
        ).select_related('mode').first()


class Plant(models.Model):
    """Растение на установке"""
    GROWTH_STAGES = [
        ('seedling', 'Проращивание'),
        ('vegetative', 'Вегетация'),
        ('flowering', 'Цветение'),
        ('harvest', 'Сбор урожая'),
    ]
    HEALTH_STATUSES = [
        ('healthy', 'Здоровое'),
        ('warning', 'Требует внимания'),
        ('critical', 'Критическое'),
    ]
    unit = models.ForeignKey(HydroponicUnit, on_delete=models.CASCADE, related_name='plants', verbose_name='Установка')
    name = models.CharField('Название', max_length=200)
    variety = models.CharField('Сорт', max_length=200, blank=True)
    planted_date = models.DateField('Дата посадки')
    growth_stage = models.CharField('Стадия роста', max_length=15, choices=GROWTH_STAGES, default='seedling')
    health_status = models.CharField('Состояние здоровья', max_length=10, choices=HEALTH_STATUSES, default='healthy')
    notes = models.TextField('Заметки по уходу', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Растение'
        verbose_name_plural = 'Растения'
        ordering = ['-planted_date']

    def __str__(self):
        return f'{self.name} ({self.variety})' if self.variety else self.name


class SensorReading(models.Model):
    """Показания датчиков (от Arduino или симулятора)"""
    SOURCE_CHOICES = [
        ('arduino', 'Arduino'),
        ('simulator', 'Симулятор'),
    ]
    unit = models.ForeignKey(HydroponicUnit, on_delete=models.CASCADE, related_name='sensor_readings', verbose_name='Установка')
    timestamp = models.DateTimeField('Время замера', auto_now_add=True, db_index=True)
    temperature = models.FloatField('Температура раствора (°C)')
    humidity = models.FloatField('Влажность воздуха (%)')
    ph_level = models.FloatField('Уровень pH')
    ec_level = models.FloatField('Электропроводность (EC)', default=0)
    water_level = models.FloatField('Уровень воды (%)', default=100)
    light_intensity = models.FloatField('Освещённость (lux)', default=0)
    source = models.CharField('Источник', max_length=10, choices=SOURCE_CHOICES, default='simulator')

    class Meta:
        verbose_name = 'Показание датчика'
        verbose_name_plural = 'Показания датчиков'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['unit', '-timestamp']),
        ]

    def __str__(self):
        return f'{self.unit.name} @ {self.timestamp:%d.%m.%Y %H:%M}'
