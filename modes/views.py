from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, FormView

from accounts.decorators import role_required
from greenhouse.models import HydroponicUnit, Plant
from notifications.services import notify_mode_change

from .forms import OperationModeForm, ModeAssignmentForm, ModeEvaluationForm
from .models import OperationMode, ModeAssignment, ModeEvaluation


# ---------------------------------------------------------------------------
#  Режимы работы (CRUD)
# ---------------------------------------------------------------------------

class ModeListView(LoginRequiredMixin, ListView):
    """Список всех режимов работы."""
    model = OperationMode
    template_name = 'modes/mode_list.html'
    context_object_name = 'modes'


@method_decorator(role_required('admin'), name='dispatch')
class ModeCreateView(LoginRequiredMixin, CreateView):
    """Создание нового режима (только для администратора)."""
    model = OperationMode
    form_class = OperationModeForm
    template_name = 'modes/mode_form.html'
    success_url = reverse_lazy('modes:mode_list')

    def form_valid(self, form):
        messages.success(self.request, 'Режим работы успешно создан.')
        return super().form_valid(form)


@method_decorator(role_required('admin'), name='dispatch')
class ModeUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование режима (только для администратора)."""
    model = OperationMode
    form_class = OperationModeForm
    template_name = 'modes/mode_form.html'
    success_url = reverse_lazy('modes:mode_list')

    def form_valid(self, form):
        messages.success(self.request, 'Режим работы успешно обновлён.')
        return super().form_valid(form)


@method_decorator(role_required('admin'), name='dispatch')
class ModeDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление режима (только для администратора, нельзя удалять системные)."""
    model = OperationMode
    template_name = 'modes/mode_confirm_delete.html'
    success_url = reverse_lazy('modes:mode_list')

    def post(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.is_system_default:
            messages.error(request, 'Нельзя удалить системный режим.')
            return redirect('modes:mode_list')
        messages.success(request, f'Режим «{obj.name}» удалён.')
        return super().post(request, *args, **kwargs)


# ---------------------------------------------------------------------------
#  Назначение режима
# ---------------------------------------------------------------------------

class AssignModeView(LoginRequiredMixin, FormView):
    """Назначение режима на установку (завершает предыдущий активный режим)."""
    form_class = ModeAssignmentForm
    template_name = 'modes/assign_mode.html'

    def dispatch(self, request, *args, **kwargs):
        self.unit = get_object_or_404(HydroponicUnit, pk=kwargs['unit_id'])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['unit'] = self.unit
        active_assignment = ModeAssignment.objects.filter(
            unit=self.unit, ended_at__isnull=True
        ).select_related('mode').first()
        ctx['current_assignment'] = active_assignment
        return ctx

    def form_valid(self, form):
        new_mode = form.cleaned_data['mode']

        # Завершаем предыдущий активный режим
        active = ModeAssignment.objects.filter(
            unit=self.unit, ended_at__isnull=True
        ).first()
        old_mode_name = 'Нет'
        if active:
            old_mode_name = active.mode.name
            active.ended_at = timezone.now()
            active.save(update_fields=['ended_at'])

        # Создаём новое назначение
        ModeAssignment.objects.create(
            unit=self.unit,
            mode=new_mode,
            assigned_by=self.request.user,
        )

        # Уведомляем пользователей о смене режима
        notify_mode_change(
            unit=self.unit,
            old_mode_name=old_mode_name,
            new_mode_name=new_mode.name,
            changed_by=self.request.user,
        )

        messages.success(
            self.request,
            f'Режим «{new_mode.name}» назначен на установку «{self.unit.name}».',
        )
        return redirect('greenhouse:unit_detail', pk=self.unit.pk)


# ---------------------------------------------------------------------------
#  Оценка эффективности
# ---------------------------------------------------------------------------

class EvaluationCreateView(LoginRequiredMixin, CreateView):
    """Создание оценки эффективности режима."""
    model = ModeEvaluation
    form_class = ModeEvaluationForm
    template_name = 'modes/evaluation_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.assignment = get_object_or_404(
            ModeAssignment, pk=kwargs['assignment_id']
        )
        return super().dispatch(request, *args, **kwargs)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Ограничиваем список растений теми, что на данной установке
        form.fields['plant'].queryset = Plant.objects.filter(
            unit=self.assignment.unit
        )
        return form

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['assignment'] = self.assignment
        return ctx

    def form_valid(self, form):
        form.instance.assignment = self.assignment
        form.instance.evaluator = self.request.user
        messages.success(self.request, 'Оценка эффективности сохранена.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('modes:evaluation_list')


class EvaluationListView(LoginRequiredMixin, ListView):
    """Список оценок эффективности с фильтрацией по установке или назначению."""
    model = ModeEvaluation
    template_name = 'modes/evaluation_list.html'
    context_object_name = 'evaluations'
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related(
            'assignment__mode', 'assignment__unit', 'plant', 'evaluator'
        )
        unit_id = self.kwargs.get('unit_id')
        if unit_id:
            qs = qs.filter(assignment__unit_id=unit_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        unit_id = self.kwargs.get('unit_id')
        if unit_id:
            ctx['unit'] = get_object_or_404(HydroponicUnit, pk=unit_id)
        return ctx
