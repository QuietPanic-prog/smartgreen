from datetime import datetime

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView

from greenhouse.models import HydroponicUnit, SensorReading
from modes.models import OperationMode, ModeAssignment, ModeEvaluation

from .exporters import generate_excel_report, generate_pdf_report


class ReportDashboardView(LoginRequiredMixin, TemplateView):
    """Панель аналитики с фильтрами по дате и установке."""
    template_name = 'reports/report_dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        date_from = self.request.GET.get('date_from', '')
        date_to = self.request.GET.get('date_to', '')
        unit_id = self.request.GET.get('unit_id', '')

        # Все установки для выпадающего списка
        ctx['units'] = HydroponicUnit.objects.filter(is_active=True)
        ctx['filters'] = {
            'date_from': date_from,
            'date_to': date_to,
            'unit_id': unit_id,
        }

        unit = None
        if unit_id:
            unit = get_object_or_404(HydroponicUnit, pk=unit_id)

        # Фильтрация показаний
        readings_qs = SensorReading.objects.all()
        if unit:
            readings_qs = readings_qs.filter(unit=unit)
        if date_from:
            try:
                readings_qs = readings_qs.filter(
                    timestamp__gte=datetime.strptime(date_from, '%Y-%m-%d')
                )
            except ValueError:
                pass
        if date_to:
            try:
                readings_qs = readings_qs.filter(
                    timestamp__lte=datetime.strptime(date_to, '%Y-%m-%d')
                )
            except ValueError:
                pass

        # Сводная статистика
        agg = readings_qs.aggregate(
            total_readings=Count('id'),
            avg_temp=Avg('temperature'),
            avg_ph=Avg('ph_level'),
        )
        # Средняя оценка
        eval_qs = ModeEvaluation.objects.all()
        if unit:
            eval_qs = eval_qs.filter(assignment__unit=unit)
        eval_agg = eval_qs.aggregate(avg_rating=Avg('rating'))

        ctx['stats'] = {
            'total_readings': agg['total_readings'] or 0,
            'avg_temp': agg['avg_temp'],
            'avg_ph': agg['avg_ph'],
            'avg_rating': eval_agg['avg_rating'],
        }

        # Режимы за период
        assignments_qs = ModeAssignment.objects.select_related('mode', 'unit').all()
        if unit:
            assignments_qs = assignments_qs.filter(unit=unit)
        mode_usage = assignments_qs.values(
            'mode__name', 'unit__name', 'started_at', 'ended_at'
        ).annotate(
            avg_rating=Avg('evaluations__rating'),
        ).order_by('-started_at')[:20]
        ctx['mode_usage'] = mode_usage

        # Наиболее эффективные режимы
        top_modes_qs = eval_qs.values('assignment__mode__name').annotate(
            avg_rating=Avg('rating'),
            eval_count=Count('id'),
        ).order_by('-avg_rating')[:10]
        # Превращаем в удобный список
        ctx['top_modes'] = [
            {'name': m['assignment__mode__name'], 'avg_rating': m['avg_rating'], 'eval_count': m['eval_count']}
            for m in top_modes_qs
        ]

        return ctx


@login_required
def export_excel(request):
    """Экспорт данных в Excel (.xlsx)."""
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    unit_id = request.GET.get('unit_id')

    unit = None
    if unit_id:
        unit = get_object_or_404(HydroponicUnit, pk=unit_id)

    excel_buffer = generate_excel_report(unit, date_from, date_to)

    filename = 'smartgreenhouse_report'
    if unit:
        filename += f'_{unit.name}'
    if date_from:
        filename += f'_from_{date_from}'
    if date_to:
        filename += f'_to_{date_to}'
    filename += '.xlsx'

    response = HttpResponse(
        excel_buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def export_pdf(request):
    """Экспорт данных в PDF."""
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    unit_id = request.GET.get('unit_id')

    unit = None
    if unit_id:
        unit = get_object_or_404(HydroponicUnit, pk=unit_id)

    pdf_buffer = generate_pdf_report(unit, date_from, date_to)

    filename = 'smartgreenhouse_report'
    if unit:
        filename += f'_{unit.name}'
    if date_from:
        filename += f'_from_{date_from}'
    if date_to:
        filename += f'_to_{date_to}'
    filename += '.pdf'

    response = HttpResponse(
        pdf_buffer.getvalue(),
        content_type='application/pdf',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
