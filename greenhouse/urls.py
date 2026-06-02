from django.urls import path

from . import views

app_name = 'greenhouse'

urlpatterns = [
    # Dashboard
    path('', views.DashboardView.as_view(), name='dashboard'),

    # Units CRUD
    path('units/', views.UnitListView.as_view(), name='unit_list'),
    path('units/create/', views.UnitCreateView.as_view(), name='unit_create'),
    path('units/<int:pk>/', views.UnitDetailView.as_view(), name='unit_detail'),
    path('units/<int:pk>/edit/', views.UnitUpdateView.as_view(), name='unit_update'),
    path('units/<int:pk>/delete/', views.UnitDeleteView.as_view(), name='unit_delete'),

    # Plants CRUD
    path('units/<int:unit_id>/plants/create/', views.PlantCreateView.as_view(), name='plant_create'),
    path('plants/<int:pk>/edit/', views.PlantUpdateView.as_view(), name='plant_update'),
    path('plants/<int:pk>/delete/', views.PlantDeleteView.as_view(), name='plant_delete'),

    # AJAX API
    path('api/sensor-data/<int:unit_id>/', views.get_sensor_data_ajax, name='sensor_data_ajax'),
]
