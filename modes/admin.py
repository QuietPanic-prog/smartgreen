from django.contrib import admin

from .models import OperationMode, ModeAssignment, ModeEvaluation


@admin.register(OperationMode)
class OperationModeAdmin(admin.ModelAdmin):
    list_display = ('name', 'target_temp_min', 'target_temp_max',
                    'target_humidity_min', 'target_humidity_max',
                    'target_ph_min', 'target_ph_max',
                    'watering_interval', 'light_hours', 'is_system_default')
    list_filter = ('is_system_default',)
    search_fields = ('name', 'description')


@admin.register(ModeAssignment)
class ModeAssignmentAdmin(admin.ModelAdmin):
    list_display = ('mode', 'unit', 'assigned_by', 'started_at', 'ended_at', 'is_active')
    list_filter = ('mode', 'unit', 'ended_at')
    raw_id_fields = ('unit', 'assigned_by')

    def is_active(self, obj):
        return obj.is_active
    is_active.boolean = True
    is_active.short_description = 'Активно'


@admin.register(ModeEvaluation)
class ModeEvaluationAdmin(admin.ModelAdmin):
    list_display = ('plant', 'rating', 'plant_health', 'evaluator', 'evaluated_at')
    list_filter = ('plant_health', 'rating')
    raw_id_fields = ('assignment', 'evaluator', 'plant')
