from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy, reverse
from django.utils.decorators import method_decorator
from django.views.generic import (
    TemplateView, ListView, DetailView,
    CreateView, UpdateView, DeleteView,
)

from accounts.decorators import role_required
from .forms import HydroponicUnitForm, PlantForm
from .models import HydroponicUnit, Plant, SensorReading


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardView(LoginRequiredMixin, TemplateView):
    """Главная панель управления"""
    template_name = 'greenhouse/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Активные установки — аннотируем атрибутами для шаблона
        units = list(HydroponicUnit.objects.filter(is_active=True))
        for unit in units:
            unit.latest_reading = unit.get_latest_reading()
            unit.active_mode = unit.get_active_mode()
        context['units'] = units

        # Последние оценки эффективности для журнала на дашборде
        from modes.models import ModeEvaluation
        context['recent_evaluations'] = ModeEvaluation.objects.select_related(
            'plant', 'assignment__mode'
        ).order_by('-evaluated_at')[:10]

        return context


# ---------------------------------------------------------------------------
# Units CRUD
# ---------------------------------------------------------------------------

class UnitListView(LoginRequiredMixin, ListView):
    """Список объектов гидропоники"""
    model = HydroponicUnit
    template_name = 'greenhouse/unit_list.html'
    context_object_name = 'object_list'
    paginate_by = 12

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for unit in context['object_list']:
            unit.latest_reading = unit.get_latest_reading()
        return context


class UnitDetailView(LoginRequiredMixin, DetailView):
    """Детальная информация об установке"""
    model = HydroponicUnit
    template_name = 'greenhouse/unit_detail.html'
    context_object_name = 'unit'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit = self.object
        context['plants'] = unit.plants.all()
        context['sensor_readings'] = unit.sensor_readings.order_by('-timestamp')[:50]
        context['active_mode'] = unit.get_active_mode()
        context['latest_reading'] = unit.get_latest_reading()
        return context


@method_decorator(role_required('admin'), name='dispatch')
class UnitCreateView(LoginRequiredMixin, CreateView):
    """Создание новой установки"""
    model = HydroponicUnit
    form_class = HydroponicUnitForm
    template_name = 'greenhouse/unit_form.html'
    success_url = reverse_lazy('greenhouse:unit_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


@method_decorator(role_required('admin'), name='dispatch')
class UnitUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование установки"""
    model = HydroponicUnit
    form_class = HydroponicUnitForm
    template_name = 'greenhouse/unit_form.html'

    def get_success_url(self):
        return reverse('greenhouse:unit_detail', kwargs={'pk': self.object.pk})


@method_decorator(role_required('admin'), name='dispatch')
class UnitDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление установки"""
    model = HydroponicUnit
    template_name = 'greenhouse/unit_confirm_delete.html'
    success_url = reverse_lazy('greenhouse:unit_list')
    context_object_name = 'unit'


# ---------------------------------------------------------------------------
# Plants CRUD
# ---------------------------------------------------------------------------

@method_decorator(role_required('admin'), name='dispatch')
class PlantCreateView(LoginRequiredMixin, CreateView):
    """Добавление растения к установке"""
    model = Plant
    form_class = PlantForm
    template_name = 'greenhouse/plant_form.html'

    def form_valid(self, form):
        form.instance.unit_id = self.kwargs['unit_id']
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('greenhouse:unit_detail', kwargs={'pk': self.kwargs['unit_id']})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unit'] = get_object_or_404(HydroponicUnit, pk=self.kwargs['unit_id'])
        return context


@method_decorator(role_required('admin'), name='dispatch')
class PlantUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование растения"""
    model = Plant
    form_class = PlantForm
    template_name = 'greenhouse/plant_form.html'

    def get_success_url(self):
        return reverse('greenhouse:unit_detail', kwargs={'pk': self.object.unit_id})


@method_decorator(role_required('admin'), name='dispatch')
class PlantDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление растения"""
    model = Plant
    template_name = 'greenhouse/plant_confirm_delete.html'
    context_object_name = 'plant'

    def get_success_url(self):
        return reverse('greenhouse:unit_detail', kwargs={'pk': self.object.unit_id})


# ---------------------------------------------------------------------------
# AJAX API
# ---------------------------------------------------------------------------

def get_sensor_data_ajax(request, unit_id):
    """AJAX-endpoint: последние показания датчиков для установки"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Необходима авторизация'}, status=401)

    unit = get_object_or_404(HydroponicUnit, pk=unit_id)
    reading = unit.get_latest_reading()

    if reading is None:
        return JsonResponse({'error': 'Нет данных'}, status=404)

    data = {
        'unit_id': unit.id,
        'unit_name': unit.name,
        'timestamp': reading.timestamp.isoformat(),
        'temperature': reading.temperature,
        'humidity': reading.humidity,
        'ph_level': reading.ph_level,
        'ec_level': reading.ec_level,
        'water_level': reading.water_level,
        'light_intensity': reading.light_intensity,
        'source': reading.source,
    }

    # Добавляем информацию об активном режиме
    active_mode = unit.get_active_mode()
    if active_mode:
        mode = active_mode.mode
        data['active_mode'] = {
            'name': mode.name,
            'target_temp_min': mode.target_temp_min,
            'target_temp_max': mode.target_temp_max,
            'target_humidity_min': mode.target_humidity_min,
            'target_humidity_max': mode.target_humidity_max,
            'target_ph_min': mode.target_ph_min,
            'target_ph_max': mode.target_ph_max,
        }

    return JsonResponse(data)
