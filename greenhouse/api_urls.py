from django.urls import path

from . import api

app_name = 'api'

urlpatterns = [
    path('sensor-data/', api.receive_sensor_data, name='receive_sensor_data'),
]
