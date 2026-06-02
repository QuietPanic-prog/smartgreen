from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class OperationMode(models.Model):
    """Режим работы установки"""
    name = models.CharField('Название режима', max_length=200)
    description = models.TextField('Описание', blank=True)
    target_temp_min = models.FloatField('Мин. температура (°C)', default=18.0)
    target_temp_max = models.FloatField('Макс. температура (°C)', default=28.0)
    target_humidity_min = models.FloatField('Мин. влажность (%)', default=50.0)
    target_humidity_max = models.FloatField('Макс. влажность (%)', default=80.0)
    target_ph_min = models.FloatField('Мин. pH', default=5.5)
    target_ph_max = models.FloatField('Макс. pH', default=6.5)
    watering_interval = models.PositiveIntegerField('Интервал полива (мин)', default=60)
    light_hours = models.PositiveIntegerField('Часы освещения', default=16)
    is_system_default = models.BooleanField('Системный режим', default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Режим работы'
        verbose_name_plural = 'Режимы работы'
        ordering = ['name']

    def __str__(self):
        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.target_temp_min >= self.target_temp_max:
            raise ValidationError('Мин. температура должна быть меньше макс.')
        if self.target_humidity_min >= self.target_humidity_max:
            raise ValidationError('Мин. влажность должна быть меньше макс.')
        if self.target_ph_min >= self.target_ph_max:
            raise ValidationError('Мин. pH должен быть меньше макс.')


class ModeAssignment(models.Model):
    """Привязка режима к установке"""
    unit = models.ForeignKey('greenhouse.HydroponicUnit', on_delete=models.CASCADE, related_name='mode_assignments', verbose_name='Установка')
    mode = models.ForeignKey(OperationMode, on_delete=models.CASCADE, related_name='assignments', verbose_name='Режим')
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Назначил')
    started_at = models.DateTimeField('Начало', auto_now_add=True)
    ended_at = models.DateTimeField('Конец', null=True, blank=True)

    class Meta:
        verbose_name = 'Назначение режима'
        verbose_name_plural = 'Назначения режимов'
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.mode.name} → {self.unit.name}'

    @property
    def is_active(self):
        return self.ended_at is None


class ModeEvaluation(models.Model):
    """Оценка эффективности режима (PLANT_STATE in conceptual schema)"""
    assignment = models.ForeignKey(ModeAssignment, on_delete=models.CASCADE, related_name='evaluations', verbose_name='Назначение')
    evaluator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Оценщик')
    plant = models.ForeignKey('greenhouse.Plant', on_delete=models.CASCADE, related_name='evaluations', verbose_name='Растение')
    rating = models.PositiveIntegerField('Оценка (1-10)', validators=[MinValueValidator(1), MaxValueValidator(10)])
    plant_health = models.CharField('Состояние растения', max_length=10, choices=[
        ('healthy', 'Здоровое'),
        ('warning', 'Требует внимания'),
        ('critical', 'Критическое'),
    ])
    comment = models.TextField('Комментарий', blank=True)
    evaluated_at = models.DateTimeField('Дата оценки', auto_now_add=True)

    class Meta:
        verbose_name = 'Оценка эффективности'
        verbose_name_plural = 'Оценки эффективности'
        ordering = ['-evaluated_at']

    def __str__(self):
        return f'{self.plant.name}: {self.rating}/10'
