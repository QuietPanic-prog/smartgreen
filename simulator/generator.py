import math
import random


class SensorDataGenerator:
    """Генерирует реалистичные данные датчиков с трендами и шумом."""

    SCENARIOS = {
        'normal': 'Нормальная работа',
        'overheat': 'Перегрев',
        'low_ph': 'Низкий pH',
        'drought': 'Засуха',
        'ideal': 'Идеальные условия',
    }

    def __init__(self, scenario='normal'):
        self.scenario = scenario
        self.tick = 0
        self.base_temp = 22.0
        self.base_humidity = 65.0
        self.base_ph = 6.0
        self.base_ec = 1.4
        self.base_water = 85.0
        self.base_light = 5000.0

        # Коррекции для сценариев
        if scenario == 'overheat':
            self.base_temp = 32.0
        elif scenario == 'low_ph':
            self.base_ph = 4.0
        elif scenario == 'drought':
            self.base_humidity = 25.0
            self.base_water = 15.0
        elif scenario == 'ideal':
            self.base_temp = 23.0
            self.base_humidity = 65.0
            self.base_ph = 6.2

    def generate(self):
        """Генерирует одно показание с реалистичным шумом."""
        self.tick += 1
        t = self.tick * 0.1  # временной множитель

        # Синусоидальное изменение + случайный шум
        temp = self.base_temp + math.sin(t) * 2 + random.gauss(0, 0.3)
        humidity = self.base_humidity + math.sin(t * 0.7) * 5 + random.gauss(0, 1.0)
        ph = self.base_ph + math.sin(t * 0.3) * 0.3 + random.gauss(0, 0.05)
        ec = self.base_ec + math.sin(t * 0.5) * 0.2 + random.gauss(0, 0.05)
        water = max(0, min(100, self.base_water + math.sin(t * 0.2) * 5 + random.gauss(0, 1.0)))
        light = max(0, self.base_light + math.sin(t * 0.4) * 500 + random.gauss(0, 50))

        return {
            'temperature': round(temp, 1),
            'humidity': round(max(0, min(100, humidity)), 1),
            'ph_level': round(max(0, min(14, ph)), 2),
            'ec_level': round(max(0, ec), 2),
            'water_level': round(water, 1),
            'light_intensity': round(max(0, light), 0),
            'source': 'simulator',
        }
