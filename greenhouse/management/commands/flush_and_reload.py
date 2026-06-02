"""
Очистка ВСЕХ данных приложений и повторная загрузка.
python manage.py flush_and_reload
"""
from django.core.management.base import BaseCommand
from django.core.management import call_command

from accounts.models import CustomUser
from greenhouse.models import HydroponicUnit, Plant, SensorReading
from modes.models import OperationMode, ModeAssignment, ModeEvaluation
from notifications.models import Notification


class Command(BaseCommand):
    help = 'Delete all app data and reload demo data'

    def handle(self, *args, **options):
        self.stdout.write('Deleting all app data...')

        # Удаляем в правильном порядке (из-за FK)
        ModeEvaluation.objects.all().delete()
        self.stdout.write('  ModeEvaluation: deleted')

        ModeAssignment.objects.all().delete()
        self.stdout.write('  ModeAssignment: deleted')

        Notification.objects.all().delete()
        self.stdout.write('  Notification: deleted')

        SensorReading.objects.all().delete()
        self.stdout.write('  SensorReading: deleted')

        Plant.objects.all().delete()
        self.stdout.write('  Plant: deleted')

        HydroponicUnit.objects.all().delete()
        self.stdout.write('  HydroponicUnit: deleted')

        OperationMode.objects.all().delete()
        self.stdout.write('  OperationMode: deleted')

        CustomUser.objects.all().delete()
        self.stdout.write('  CustomUser: deleted')

        self.stdout.write(self.style.WARNING('\nAll data deleted. Reloading...'))
        call_command('load_demo')
