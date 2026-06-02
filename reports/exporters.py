import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from django.db.models import Avg, Count

from greenhouse.models import SensorReading, HydroponicUnit
from modes.models import ModeAssignment, ModeEvaluation


def _parse_dates(date_from, date_to):
    """Парсинг строк дат в объекты datetime."""
    fmt = '%Y-%m-%d'
    try:
        d_from = datetime.strptime(date_from, fmt) if date_from else None
    except (ValueError, TypeError):
        d_from = None
    try:
        d_to = datetime.strptime(date_to, fmt) if date_to else None
    except (ValueError, TypeError):
        d_to = None
    return d_from, d_to


def _get_readings_qs(unit, date_from, date_to):
    """Получение QuerySet показаний датчиков с фильтрацией."""
    qs = SensorReading.objects.all()
    if unit:
        qs = qs.filter(unit=unit)
    if date_from:
        qs = qs.filter(timestamp__gte=date_from)
    if date_to:
        qs = qs.filter(timestamp__lte=date_to)
    return qs


def _get_assignments_qs(unit, date_from, date_to):
    """Получение QuerySet назначений режимов с фильтрацией."""
    qs = ModeAssignment.objects.select_related('mode', 'unit', 'assigned_by')
    if unit:
        qs = qs.filter(unit=unit)
    if date_from:
        qs = qs.filter(started_at__gte=date_from)
    if date_to:
        qs = qs.filter(started_at__lte=date_to)
    return qs


# ---------------------------------------------------------------------------
#  Excel
# ---------------------------------------------------------------------------

def generate_excel_report(unit, date_from, date_to):
    """
    Генерация Excel-отчёта с двумя листами:
      1) Показания датчиков
      2) Назначения режимов и оценки
    Возвращает BytesIO с содержимым .xlsx файла.
    """
    d_from, d_to = _parse_dates(date_from, date_to)
    wb = Workbook()

    # Стили
    header_font = Font(bold=True, color='FFFFFF', size=11)
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin'),
    )

    # ---- Лист 1: Показания датчиков ----
    ws1 = wb.active
    ws1.title = 'Показания датчиков'

    sensor_headers = [
        'Установка', 'Дата/время', 'Температура (°C)', 'Влажность (%)',
        'pH', 'EC', 'Уровень воды (%)', 'Освещённость (lux)', 'Источник',
    ]
    for col_idx, header in enumerate(sensor_headers, 1):
        cell = ws1.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    readings = _get_readings_qs(unit, d_from, d_to).select_related('unit').order_by('-timestamp')[:5000]
    for row_idx, reading in enumerate(readings, 2):
        data = [
            reading.unit.name,
            reading.timestamp.strftime('%d.%m.%Y %H:%M'),
            reading.temperature,
            reading.humidity,
            reading.ph_level,
            reading.ec_level,
            reading.water_level,
            reading.light_intensity,
            reading.get_source_display(),
        ]
        for col_idx, value in enumerate(data, 1):
            cell = ws1.cell(row=row_idx, column=col_idx, value=value)
            cell.border = thin_border

    # Автоширина столбцов
    for col_idx in range(1, len(sensor_headers) + 1):
        col_letter = get_column_letter(col_idx)
        ws1.column_dimensions[col_letter].width = max(14, len(sensor_headers[col_idx - 1]) + 4)

    # ---- Лист 2: Назначения режимов и оценки ----
    ws2 = wb.create_sheet('Режимы и оценки')

    assignment_headers = [
        'Установка', 'Режим', 'Назначил', 'Начало', 'Конец',
        'Растение', 'Оценка', 'Состояние', 'Комментарий', 'Дата оценки',
    ]
    for col_idx, header in enumerate(assignment_headers, 1):
        cell = ws2.cell(row=1, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    assignments = _get_assignments_qs(unit, d_from, d_to)
    row_idx = 2
    for assignment in assignments:
        evaluations = assignment.evaluations.select_related('plant').all()
        if evaluations.exists():
            for evaluation in evaluations:
                data = [
                    assignment.unit.name,
                    assignment.mode.name,
                    str(assignment.assigned_by) if assignment.assigned_by else '—',
                    assignment.started_at.strftime('%d.%m.%Y %H:%M'),
                    assignment.ended_at.strftime('%d.%m.%Y %H:%M') if assignment.ended_at else 'Активен',
                    evaluation.plant.name,
                    evaluation.rating,
                    evaluation.get_plant_health_display(),
                    evaluation.comment or '—',
                    evaluation.evaluated_at.strftime('%d.%m.%Y %H:%M'),
                ]
                for col_idx, value in enumerate(data, 1):
                    cell = ws2.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = thin_border
                row_idx += 1
        else:
            data = [
                assignment.unit.name,
                assignment.mode.name,
                str(assignment.assigned_by) if assignment.assigned_by else '—',
                assignment.started_at.strftime('%d.%m.%Y %H:%M'),
                assignment.ended_at.strftime('%d.%m.%Y %H:%M') if assignment.ended_at else 'Активен',
                '—', '—', '—', '—', '—',
            ]
            for col_idx, value in enumerate(data, 1):
                cell = ws2.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
            row_idx += 1

    for col_idx in range(1, len(assignment_headers) + 1):
        col_letter = get_column_letter(col_idx)
        ws2.column_dimensions[col_letter].width = max(14, len(assignment_headers[col_idx - 1]) + 4)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


# ---------------------------------------------------------------------------
#  PDF
# ---------------------------------------------------------------------------

def generate_pdf_report(unit, date_from, date_to):
    """
    Генерация PDF-отчёта:
      - Заголовок, период, установка
      - Таблица средних показаний датчиков
      - Таблица оценок режимов
      - Итоговая статистика
    Возвращает BytesIO с содержимым PDF файла.
    """
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    )

    d_from, d_to = _parse_dates(date_from, date_to)
    output = io.BytesIO()

    doc = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # --- Заголовок ---
    title_style = styles['Title']
    elements.append(Paragraph('SmartGreenhouse — Otchet', title_style))
    elements.append(Spacer(1, 5 * mm))

    # Период и установка
    info_parts = []
    if unit:
        info_parts.append(f'Ustanovka: {unit.name}')
    if date_from:
        info_parts.append(f'S: {date_from}')
    if date_to:
        info_parts.append(f'Po: {date_to}')
    if info_parts:
        elements.append(Paragraph(' | '.join(info_parts), styles['Normal']))
        elements.append(Spacer(1, 5 * mm))

    # --- Таблица средних показаний датчиков ---
    elements.append(Paragraph('Srednie pokazaniya datchikov', styles['Heading2']))
    elements.append(Spacer(1, 3 * mm))

    readings_qs = _get_readings_qs(unit, d_from, d_to)

    if unit:
        avg_data = readings_qs.aggregate(
            avg_temp=Avg('temperature'),
            avg_humidity=Avg('humidity'),
            avg_ph=Avg('ph_level'),
            avg_ec=Avg('ec_level'),
            avg_water=Avg('water_level'),
            avg_light=Avg('light_intensity'),
        )
        sensor_table_data = [
            ['Parametr', 'Srednee znachenie'],
            ['Temperatura (C)', f"{avg_data['avg_temp']:.1f}" if avg_data['avg_temp'] else '—'],
            ['Vlazhnost (%)', f"{avg_data['avg_humidity']:.1f}" if avg_data['avg_humidity'] else '—'],
            ['pH', f"{avg_data['avg_ph']:.2f}" if avg_data['avg_ph'] else '—'],
            ['EC', f"{avg_data['avg_ec']:.2f}" if avg_data['avg_ec'] else '—'],
            ['Uroven vody (%)', f"{avg_data['avg_water']:.1f}" if avg_data['avg_water'] else '—'],
            ['Osveshchyonnost (lux)', f"{avg_data['avg_light']:.0f}" if avg_data['avg_light'] else '—'],
        ]
    else:
        # По каждой установке
        units_agg = readings_qs.values('unit__name').annotate(
            avg_temp=Avg('temperature'),
            avg_humidity=Avg('humidity'),
            avg_ph=Avg('ph_level'),
            count=Count('id'),
        ).order_by('unit__name')

        sensor_table_data = [['Ustanovka', 'Temp (C)', 'Vlazhnost (%)', 'pH', 'Kol-vo zamerov']]
        for row in units_agg:
            sensor_table_data.append([
                row['unit__name'],
                f"{row['avg_temp']:.1f}" if row['avg_temp'] else '—',
                f"{row['avg_humidity']:.1f}" if row['avg_humidity'] else '—',
                f"{row['avg_ph']:.2f}" if row['avg_ph'] else '—',
                str(row['count']),
            ])

    if len(sensor_table_data) > 1:
        sensor_table = Table(sensor_table_data, repeatRows=1)
        sensor_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        elements.append(sensor_table)
    else:
        elements.append(Paragraph('Net dannykh za vybranny period.', styles['Normal']))

    elements.append(Spacer(1, 8 * mm))

    # --- Таблица оценок режимов ---
    elements.append(Paragraph('Otsenki rezhimov', styles['Heading2']))
    elements.append(Spacer(1, 3 * mm))

    eval_qs = ModeEvaluation.objects.select_related(
        'assignment__mode', 'assignment__unit', 'plant'
    )
    if unit:
        eval_qs = eval_qs.filter(assignment__unit=unit)
    if d_from:
        eval_qs = eval_qs.filter(evaluated_at__gte=d_from)
    if d_to:
        eval_qs = eval_qs.filter(evaluated_at__lte=d_to)

    eval_agg = eval_qs.values(
        'assignment__mode__name'
    ).annotate(
        avg_rating=Avg('rating'),
        count=Count('id'),
    ).order_by('-avg_rating')

    eval_table_data = [['Rezhim', 'Srednyaya otsenka', 'Kol-vo otsenok']]
    for row in eval_agg:
        eval_table_data.append([
            row['assignment__mode__name'],
            f"{row['avg_rating']:.1f}",
            str(row['count']),
        ])

    if len(eval_table_data) > 1:
        eval_table = Table(eval_table_data, repeatRows=1)
        eval_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
        ]))
        elements.append(eval_table)
    else:
        elements.append(Paragraph('Net otsenok za vybranny period.', styles['Normal']))

    elements.append(Spacer(1, 8 * mm))

    # --- Итоговая статистика ---
    elements.append(Paragraph('Itogovaya statistika', styles['Heading2']))
    elements.append(Spacer(1, 3 * mm))

    total_readings = readings_qs.count()
    total_assignments = _get_assignments_qs(unit, d_from, d_to).count()
    total_evaluations = eval_qs.count()

    summary_data = [
        ['Pokazatel', 'Znachenie'],
        ['Vsego zamerov', str(total_readings)],
        ['Naznacheny rezhimov', str(total_assignments)],
        ['Otsenok effektivnosti', str(total_evaluations)],
    ]

    summary_table = Table(summary_data, repeatRows=1)
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#548235')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(summary_table)

    doc.build(elements)
    output.seek(0)
    return output
