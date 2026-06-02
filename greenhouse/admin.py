from django.contrib import admin

from .models import HydroponicUnit, Plant, SensorReading


@admin.register(HydroponicUnit)
class HydroponicUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'unit_type', 'location', 'is_active', 'created_by', 'created_at')
    list_filter = ('unit_type', 'is_active', 'created_at')
    search_fields = ('name', 'description', 'location')
    list_editable = ('is_active',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'


@admin.register(Plant)
class PlantAdmin(admin.ModelAdmin):
    list_display = ('name', 'variety', 'unit', 'growth_stage', 'health_status', 'planted_date')
    list_filter = ('growth_stage', 'health_status', 'unit')
    search_fields = ('name', 'variety', 'notes')
    list_editable = ('growth_stage', 'health_status')
    date_hierarchy = 'planted_date'
    raw_id_fields = ('unit',)


@admin.register(SensorReading)
class SensorReadingAdmin(admin.ModelAdmin):
    list_display = (
        'unit', 'timestamp', 'temperature', 'humidity',
        'ph_level', 'ec_level', 'water_level', 'light_intensity', 'source',
    )
    list_filter = ('source', 'unit', 'timestamp')
    search_fields = ('unit__name',)
    date_hierarchy = 'timestamp'
    readonly_fields = ('timestamp',)
    raw_id_fields = ('unit',)
    list_per_page = 50
