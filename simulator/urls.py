from django.urls import path

from . import views

app_name = 'simulator'

urlpatterns = [
    path('', views.SimulatorControlView.as_view(), name='control_panel'),
    path('start/', views.start_simulation_ajax, name='start'),
    path('stop/', views.stop_simulation_ajax, name='stop'),
    path('status/', views.simulation_status_ajax, name='status'),
]
