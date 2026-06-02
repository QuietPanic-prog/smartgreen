# -*- coding: utf-8 -*-
import os
import sys
import docx
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from copy import deepcopy

def set_table_borders(table):
    tblPr = table._element.xpath('w:tblPr')
    if tblPr:
        borders = tblPr[0].xpath('w:tblBorders')
        if borders:
            tblPr[0].remove(borders[0])
        new_borders = parse_xml(
            '<w:tblBorders %s>'
            '  <w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '  <w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '  <w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '  <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
            '</w:tblBorders>' % nsdecls('w')
        )
        tblPr[0].append(new_borders)

def copy_section_properties(src_sec, dest_sec):
    # Копирование полей и размеров
    dest_sec.top_margin = src_sec.top_margin
    dest_sec.bottom_margin = src_sec.bottom_margin
    dest_sec.left_margin = src_sec.left_margin
    dest_sec.right_margin = src_sec.right_margin
    dest_sec.page_width = src_sec.page_width
    dest_sec.page_height = src_sec.page_height
    dest_sec.header_distance = src_sec.header_distance
    dest_sec.footer_distance = src_sec.footer_distance
    dest_sec.different_first_page_header_footer = src_sec.different_first_page_header_footer

    # Копирование колонтитулов
    def copy_hf(src_hf, dest_hf):
        dest_hf.is_linked_to_previous = src_hf.is_linked_to_previous
        if not src_hf.is_linked_to_previous:
            dest_el = dest_hf._element
            dest_el.clear()
            for child in src_hf._element:
                dest_el.append(deepcopy(child))

    copy_hf(src_sec.header, dest_sec.header)
    copy_hf(src_sec.footer, dest_sec.footer)
    
    if src_sec.different_first_page_header_footer:
        if hasattr(src_sec, "first_page_header") and src_sec.first_page_header:
            copy_hf(src_sec.first_page_header, dest_sec.first_page_header)
        if hasattr(src_sec, "first_page_footer") and src_sec.first_page_footer:
            copy_hf(src_sec.first_page_footer, dest_sec.first_page_footer)

def strip_all_italics(doc):
    # Убираем курсив из основного текста
    for p in doc.paragraphs:
        for r in p.runs:
            r.italic = False
            
    # Убираем курсив из ячеек таблиц
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for r in p.runs:
                        r.italic = False
                        
    # Убираем курсив из колонтитулов
    for sec in doc.sections:
        for hf_name in ['header', 'footer', 'first_page_header', 'first_page_footer']:
            try:
                hf = getattr(sec, hf_name, None)
                if hf:
                    for p in hf.paragraphs:
                        for r in p.runs:
                            r.italic = False
                    for tbl in hf.tables:
                        for row in tbl.rows:
                            for cell in row.cells:
                                for p in cell.paragraphs:
                                    for r in p.runs:
                                        r.italic = False
            except Exception:
                pass

def create_document():
    # Загружаем стили из примера
    doc_src = Document("example_kursach.docx")
    doc = Document()
    
    # Копируем стили из шаблона в новый документ
    doc.styles._element.clear()
    for child in doc_src.styles._element:
        doc.styles._element.append(deepcopy(child))

    # Настраиваем 3 секции в новом документе (0 - Титульный, 1 - Аннотация, 2 - Основной текст)
    # По умолчанию создается 1 секция. Добавляем еще две через разрыв разделов.
    # Но текст будем добавлять последовательно, создавая разрывы на лету.

    # Базовые стили для текста
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(14)
    font.color.rgb = RGBColor(0, 0, 0)
    font.italic = False
    
    p_format = style.paragraph_format
    p_format.line_spacing = 1.5
    p_format.space_after = Pt(0)
    p_format.space_before = Pt(0)
    p_format.first_line_indent = Inches(0.49)  # 1.25 см
    
    # Вспомогательные функции добавления текста
    def add_p(text, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.first_line_indent = Inches(0.49)
        p.paragraph_format.line_spacing = 1.5
        run = p.add_run(text)
        run.bold = bold
        run.italic = False
        return p

    def add_h1(text, page_break=True):
        if page_break:
            doc.add_page_break()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.italic = False
        run.font.size = Pt(16)
        run.font.name = 'Times New Roman'
        return p

    def add_h2(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Inches(0.49)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.italic = False
        run.font.size = Pt(14)
        run.font.name = 'Times New Roman'
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.first_line_indent = Inches(0.49)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.bold = True
        run.italic = False
        run.font.size = Pt(14)
        run.font.name = 'Times New Roman'
        return p

    def add_gost_table(headers, rows, col_widths=None):
        table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Настройка стилей заголовков
        hdr_cells = table.rows[0].cells
        for idx, header in enumerate(headers):
            hdr_cells[idx].text = header
            p = hdr_cells[idx].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Inches(0)
            p.paragraph_format.line_spacing = 1.0
            run = p.runs[0]
            run.bold = True
            run.italic = False
            run.font.size = Pt(12)
            run.font.name = 'Times New Roman'

        # Заполнение ячеек
        for r_idx, row_data in enumerate(rows):
            row_cells = table.rows[r_idx + 1].cells
            for c_idx, val in enumerate(row_data):
                row_cells[c_idx].text = str(val)
                p = row_cells[c_idx].paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx != 0 else WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.first_line_indent = Inches(0)
                p.paragraph_format.line_spacing = 1.0
                if len(p.runs) > 0:
                    run = p.runs[0]
                    run.italic = False
                    run.font.size = Pt(11)
                    run.font.name = 'Times New Roman'

        # Настройка ширины колонок
        if col_widths:
            for row in table.rows:
                for idx, width in enumerate(col_widths):
                    row.cells[idx].width = Inches(width)
                    
        # Черные границы
        set_table_borders(table)
        return table

    def add_list_item(text, index=None):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Inches(0.49)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run()
        if index is not None:
            run.text = f"{index}) "
        else:
            run.text = "– "
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        run.italic = False
        return p

    def add_figure_placeholder(caption, detailed_instructions):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(12)
        
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.0)
        
        cell_p = cell.paragraphs[0]
        cell_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cell_p.paragraph_format.first_line_indent = Inches(0)
        cell_p.paragraph_format.line_spacing = 1.15
        
        run_box = cell_p.add_run("\n[МЕСТО ДЛЯ СКРИНШОТА]\n\n")
        run_box.bold = True
        run_box.font.size = Pt(12)
        run_box.font.name = 'Times New Roman'
        run_box.italic = False
        
        run_desc = cell_p.add_run(f"Инструкция для вставки:\n{detailed_instructions}\n")
        run_desc.italic = False
        run_desc.font.size = Pt(10)
        run_desc.font.name = 'Times New Roman'
        
        set_table_borders(table)
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.first_line_indent = Inches(0)
        p_cap.paragraph_format.space_before = Pt(6)
        p_cap.paragraph_format.space_after = Pt(12)
        p_cap.paragraph_format.keep_with_next = False
        run_cap = p_cap.add_run(caption)
        run_cap.font.name = 'Times New Roman'
        run_cap.font.size = Pt(12)
        run_cap.italic = False

    def add_code(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.font.name = 'Consolas'
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0, 0, 0)
        run.italic = False
        return p

    # ================= 1. СЕКЦИЯ 0 (Титульный лист) =================
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.first_line_indent = Inches(0)
    p_title.paragraph_format.line_spacing = 1.15
    run = p_title.add_run(
        "Министерство науки и высшего образования Российской Федерации\n"
        "Муромский институт (филиал)\n"
        "федерального государственного бюджетного образовательного учреждения\n"
        "высшего образования\n"
        "«Владимирский государственный университет имени Александра Григорьевича\n"
        "и Николая Григорьевича Столетовых»\n"
        "(МИ ВлГУ)\n\n"
        "Факультет информационных технологий и радиоэлектроники (ФИТР)\n"
        "Кафедра «Программная инженерия» (ПИН)\n\n\n\n\n"
    )
    run.font.size = Pt(12)
    run.font.name = 'Times New Roman'
    run.italic = False
    
    run_course = p_title.add_run("КУРСОВАЯ РАБОТА\n")
    run_course.bold = True
    run_course.font.size = Pt(18)
    run_course.font.name = 'Times New Roman'
    run_course.italic = False
    
    run_subject = p_title.add_run("по дисциплине «Распределенные системы обработки данных»\n\n")
    run_subject.font.size = Pt(14)
    run_subject.font.name = 'Times New Roman'
    run_subject.italic = False
    
    run_topic = p_title.add_run("на тему: «Распределенная информационная система управления\nумной теплицей»\n\n\n\n\n")
    run_topic.bold = True
    run_topic.font.size = Pt(16)
    run_topic.font.name = 'Times New Roman'
    run_topic.italic = False

    p_info = doc.add_paragraph()
    p_info.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_info.paragraph_format.first_line_indent = Inches(0)
    p_info.paragraph_format.line_spacing = 1.15
    run_info = p_info.add_run(
        "Руководитель:\n"
        "к.т.н., доцент каф. ПИН\n"
        "Холкина Н.Е. ___________________\n"
        "                  (подпись, дата)\n\n"
        "Студент группы ПИН-123:\n"
        "Царёв А.С. ___________________\n"
        "                  (подпись, дата)\n\n\n\n\n"
    )
    run_info.font.size = Pt(12)
    run_info.font.name = 'Times New Roman'
    run_info.italic = False

    p_year = doc.add_paragraph()
    p_year.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_year.paragraph_format.first_line_indent = Inches(0)
    run_year = p_year.add_run("Муром, 2026")
    run_year.font.size = Pt(12)
    run_year.font.name = 'Times New Roman'
    run_year.italic = False

    # ================= 2. СЕКЦИЯ 1 (Аннотация) =================
    sec1 = doc.add_section(docx.enum.section.WD_SECTION_START.NEW_PAGE)
    
    add_h1("Аннотация", page_break=False)
    add_p(
        "Данная курсовая работа посвящена проектированию и разработке распределенной информационной "
        "системы управления умной теплицей на базе веб-фреймворка Django и системы управления базами "
        "данных PostgreSQL. Проект объединяет аппаратный и программный уровни автоматизации "
        "сельскохозяйственного микроклимата: считывание физических параметров с датчиков установки "
        "(температура, влажность воздуха, уровень pH питательного раствора, электропроводность EC, "
        "уровень воды и освещенность), передачу данных по сетевым протоколам и их последующую "
        "обработку, хранение, визуализацию и интеллектуальный мониторинг на центральном сервере."
    )
    add_p(
        "В работе детально описана архитектура распределенного взаимодействия модулей, построена "
        "структурированная реляционная схема базы данных, разработаны программные алгоритмы приема "
        "телеметрии через HTTP API, гибкого управления агрономическими режимами выращивания растений, "
        "аналитического формирования отчетов в форматах PDF и Excel, а также встроена система автоматического "
        "оповещения пользователей о критических отклонениях параметров климата посредством электронной почты "
        "и веб-уведомлений. Разделы тестирования охватывают модульные (unit) тесты, тестирование по методу "
        "«черного ящика» (классы эквивалентности и граничные значения) и «белого ящика» (покрытие ветвлений и операторов API)."
    )
    add_p(
        "Работа содержит 15 иллюстраций, 5 таблиц и 1 приложение. При разработке использовано 5 литературных источников."
    )

    add_p("Abstract", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=18)
    add_p(
        "This course work is dedicated to the design and development of a distributed information system "
        "for smart greenhouse management based on the Django web framework and the PostgreSQL database "
        "management system. The project integrates hardware and software levels of agricultural microclimate "
        "automation: reading physical parameters from hydroponic unit sensors (temperature, air humidity, "
        "nutrient solution pH, EC level, water level, and light intensity), transmitting data via network protocols, "
        "and its subsequent processing, storage, visualization, and intelligent monitoring on the central server."
    )
    add_p(
        "The work details the architecture of distributed module interaction, defines a structured relational database "
        "schema, implements software algorithms for telemetry ingestion via an HTTP API, flexible management "
        "of crop cultivation modes, analytical generation of PDF/Excel reports, and an automatic notification system "
        "to alert users about critical microclimate deviations via email and web UI. The testing sections cover unit tests, "
        "black-box testing (equivalence classes and boundary values), and white-box testing (API statement and branch coverage)."
    )
    add_p(
        "The document contains 15 illustrations, 5 tables, and 1 appendix. 5 bibliographic sources were used."
    )

    # ================= 3. СЕКЦИЯ 2 (Содержание, Введение, Основная часть) =================
    sec2 = doc.add_section(docx.enum.section.WD_SECTION_START.NEW_PAGE)
    
    # Содержание
    add_h1("Содержание", page_break=False)
    add_p("Введение ............................................................................................................ 3", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("1. Анализ технического задания ....................................................................... 5", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("2. Описание архитектуры распределенной системы ...................................... 8", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    2.1. Концептуальная схема взаимодействия модулей .............................. 8", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    2.2. Протокол передачи данных и структура REST API ............................ 10", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("3. Проектирование базы данных и моделей ................................................... 12", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    3.1. Инфологическое и даталогическое проектирование ............................ 12", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    3.2. Описание Django-моделей данных ..................................................... 14", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("4. Разработка программных модулей ............................................................. 18", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    4.1. Модуль авторизации и разделения прав доступа .............................. 18", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    4.2. Модуль управления гидропонными установками и агрорежимами .... 20", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    4.3. Модуль аналитических отчетов и выгрузки данных ........................... 22", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    4.4. Модуль симуляции аппаратного обеспечения ................................... 24", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("5. Подробное тестирование системы .............................................................. 26", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    5.1. Модульные тесты (Unit testing) ........................................................... 26", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    5.2. Тестирование по методу «Черного ящика» ......................................... 28", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("    5.3. Тестирование по методу «Белого ящика» ......................................... 32", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("6. Руководство пользователя ............................................................................ 37", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("7. Руководство программиста ............................................................................ 41", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("Заключение ..................................................................................................... 44", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("Список литературы .......................................................................................... 45", align=WD_ALIGN_PARAGRAPH.LEFT)
    add_p("Приложение А. Ссылка на репозиторий проекта ................................................... 46", align=WD_ALIGN_PARAGRAPH.LEFT)

    # Введение
    add_h1("Введение", page_break=True)
    add_p(
        "В условиях стремительного развития цифровых технологий автоматизация и внедрение концепции "
        "Интернета вещей (IoT) проникают во все сферы человеческой деятельности, включая сельское хозяйство. "
        "Создание контролируемых микроклиматических условий для интенсивного растениеводства – "
        "умных теплиц и гидропонных установок – представляет собой высокотехнологичную область, "
        "требующую применения современных распределенных информационных систем обработки данных. Такие системы "
        "позволяют не только снизить трудозатраты и исключить влияние человеческого фактора, но и оптимизировать "
        "расход водных ресурсов и питательных растворов, добиваясь максимальной урожайности культур."
    )
    add_p(
        "Разработка информационной системы управления умной теплицей является комплексной междисциплинарной "
        "задачей. Аппаратный уровень системы включает в себя контроллеры семейства Arduino/ESP, оснащенные "
        "набором датчиков для измерения физико-химических показателей раствора и окружающей среды. Программный "
        "уровень – центральный веб-интерфейс – отвечает за аггрегацию, долгосрочное хранение, интеллектуальный "
        "анализ поступающих данных и автоматическое реагирование на нештатные ситуации. Интеграция этих "
        "уровней формирует распределенную структуру, в которой обработка данных разделена между локальными "
        "микроконтроллерами (первичная фильтрация и опрос датчиков) и центральным веб-сервером (хранение истории, "
        "бизнес-логика, пользовательский интерфейс и оповещения)."
    )
    add_p(
        "Использование распределенных архитектур повышает живучесть всей теплицы. Локальный контроллер сохраняет "
        "способность выполнять базовые циклы жизнеобеспечения (например, полив по таймеру) даже при обрыве связи "
        "с базовым сервером, а при восстановлении сетевого подключения выгружает всю накопленную историю измерений. "
        "Центральный веб-сервер, со своей стороны, берет на себя наиболее ресурсоемкие операции по обработке данных: "
        "построение сложных аналитических графиков, экспорт объемных документов в Excel/PDF и отправку реальных "
        "почтовых сообщений по сети SMTP."
    )
    add_p("Для достижения поставленной цели необходимо решить следующие задачи:")
    add_list_item("Выполнить детальный анализ требований технического задания к информационной системе;", 1)
    add_list_item("Спроектировать распределенную архитектуру системы, определяющую протоколы взаимодействия аппаратной части (Arduino) и программного сервера (Django);", 2)
    add_list_item("Разработать инфологическую и даталогическую модели базы данных PostgreSQL;", 3)
    add_list_item("Реализовать бэкенд-логику системы на языке Python с использованием архитектуры MTV веб-фреймворка Django;", 4)
    add_list_item("Создать удобный и интуитивно понятный адаптивный пользовательский интерфейс для мониторинга и администрирования;", 5)
    add_list_item("Провести глубокое всестороннее тестирование программных модулей, включая методы модульного (unit), «черного» и «белого» ящиков, для обеспечения отказоустойчивости и надежности системы.", 6)

    # Глава 1. Анализ технического задания (Импорт из АТЗ.docx)
    add_h1("1. Анализ технического задания", page_break=True)
    
    atz_imported = False
    atz_path = r"M:\Практика\Курсач\3 курс\РСОД\АТЗ.docx"
    if os.path.exists(atz_path):
        try:
            atz_doc = Document(atz_path)
            # Извлекаем параграфы 34-76 (индексы соответствуют телу главы 1)
            for idx in range(34, 77):
                p_text = atz_doc.paragraphs[idx].text.strip()
                if not p_text:
                    continue
                
                # Анализируем заголовки и преобразуем их
                if p_text.startswith("Описание предметной области") or \
                   p_text.startswith("2. Название программы") or \
                   p_text.startswith("3. Основание для разработки") or \
                   p_text.startswith("4. Назначение разработки") or \
                   p_text.startswith("5. Технические требования") or \
                   p_text.startswith("5.1.") or p_text.startswith("5.2.") or \
                   p_text.startswith("5.3.") or p_text.startswith("5.4.") or \
                   p_text.startswith("5.5."):
                    add_h2(p_text)
                # Маркированные списки
                elif p_text.startswith("- ") or p_text.startswith("– "):
                    item_txt = p_text[2:].strip()
                    for line in item_txt.split('\n'):
                        if line.strip():
                            add_list_item(line.strip())
                # Нумерованные списки
                elif p_text.startswith("1)") or p_text.startswith("2)") or p_text.startswith("3)") or \
                     p_text.startswith("4)") or p_text.startswith("5)") or p_text.startswith("6)") or \
                     p_text.startswith("7)") or p_text.startswith("8)"):
                    parts = p_text.split(")", 1)
                    idx_num = int(parts[0])
                    item_txt = parts[1].strip()
                    for line in item_txt.split('\n'):
                        if line.strip():
                            add_list_item(line.strip(), index=idx_num)
                else:
                    # Обычный абзац (сплитим по \n, чтобы не допускать Shift+Enter)
                    for line in p_text.split('\n'):
                        if line.strip():
                            add_p(line.strip())
            atz_imported = True
            print("IMPORTED SUCCESSFULLY FROM ATZ.docx")
        except Exception as e:
            print(f"Error loading ATZ.docx: {e}")
            
    if not atz_imported:
        # Резервный сухой текст на случай отсутствия АТЗ.docx
        add_p(
            "В рамках технического задания на разработку распределенной информационной системы управления умной "
            "теплицей сформулированы требования к функциональным возможностям, техническим характеристикам и "
            "архитектуре взаимодействия программно-аппаратных модулей. Основное назначение системы – обеспечение "
            "автоматизированного контроля и управления сетью гидропонных установок, считывание параметров с датчиков "
            "и их обработка на центральном сервере."
        )
        add_p("Основные требования к системе:")
        add_list_item("Сбор и обработка данных датчиков в режиме реального времени;")
        add_list_item("Хранение истории измерений в базе данных PostgreSQL;")
        add_list_item("Адаптивный пользовательский веб-интерфейс;")
        add_list_item("Оповещение о выходе контролируемых показателей за установленные границы.")

    # Глава 2. Описание архитектуры распределенной системы
    add_h1("2. Описание архитектуры распределенной системы", page_break=True)
    
    add_h2("2.1. Концептуальная схема взаимодействия модулей")
    add_p(
        "Проектируемая система построена по классической распределенной клиент-серверной архитектуре. "
        "Аппаратный узел (микроконтроллер Arduino с Wi-Fi или Ethernet-модулем) выступает в роли "
        "«тонкого клиента», выполняющего циклический опрос физических датчиков и отправку полученных данных "
        "на центральный сервер по протоколу HTTP POST. Центральный веб-сервер на Django обрабатывает запросы, "
        "записывает данные в PostgreSQL, анализирует их на предмет выхода за границы нормы и предоставляет "
        "веб-интерфейс для операторов."
    )
    add_p(
        "Для удобства визуализации ниже приведена структура взаимодействия распределенных модулей теплицы. "
        "Пользователь может воссоздать данную схему в инструментарии draw.io, используя стандартные элементы (блочные "
        "связи и стрелки)."
    )
    
    add_p("Код структуры для draw.io (XML-представление схемы):")
    add_code(
        '<mxGraphModel>\n'
        '  <root>\n'
        '    <mxCell id="0" />\n'
        '    <mxCell id="1" parent="0" />\n'
        '    <mxCell id="2" value="Датчики теплицы (Temp, pH, EC, Light)" style="rounded=1;" vertex="1" parent="1">\n'
        '      <mxGeometry x="40" y="80" width="160" height="60" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxCell id="3" value="Контроллер Arduino (ESP32/ESP8266)" style="rounded=1;" vertex="1" parent="1">\n'
        '      <mxGeometry x="40" y="200" width="160" height="60" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxCell id="4" value="Django Web API (Прием JSON)" style="rounded=1;" vertex="1" parent="1">\n'
        '      <mxGeometry x="280" y="200" width="160" height="60" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxCell id="5" value="База данных PostgreSQL" style="shape=cylinder;" vertex="1" parent="1">\n'
        '      <mxGeometry x="280" y="320" width="160" height="80" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxCell id="6" value="Интерфейс пользователя (AJAX Dashboard)" style="rounded=1;" vertex="1" parent="1">\n'
        '      <mxGeometry x="520" y="200" width="180" height="60" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxCell id="7" value="Почтовый сервер (SMTP/Gmail)" style="rounded=1;" vertex="1" parent="1">\n'
        '      <mxGeometry x="520" y="80" width="180" height="60" as="geometry" />\n'
        '    </mxCell>\n'
        '    <mxGeometry as="geometry" relative="1" />\n'
        '    <mxCell id="8" source="2" target="3" edge="1" parent="1" />\n'
        '    <mxCell id="9" value="HTTP POST (JSON)" source="3" target="4" edge="1" parent="1" />\n'
        '    <mxCell id="10" value="SQL Queries" source="4" target="5" edge="1" parent="1" />\n'
        '    <mxCell id="11" value="REST JSON API" source="4" target="6" edge="1" parent="1" />\n'
        '    <mxCell id="12" value="SMTP Email Alerts" source="4" target="7" edge="1" parent="1" />\n'
        '  </root>\n'
        '</mxGraphModel>'
    )
    
    add_figure_placeholder(
        "Рисунок 1 – Концептуальная архитектура распределенной системы умной теплицы",
        "Создайте новую диаграмму в draw.io, импортируйте XML-код выше или нарисуйте схему вручную. "
        "Экспортируйте схему как PNG-изображение и вставьте ее в эту рамку."
    )

    add_h2("2.2. Протокол передачи данных и структура REST API")
    add_p(
        "Обмен данными между аппаратными датчиками и сервером осуществляется посредством отправки HTTP POST "
        "запросов на специализированный сетевой адрес (Endpoint): `/api/sensor-data/`. Для минимизации трафика и "
        "обеспечения структурированности передаваемой информации используется формат представления данных JSON "
        "(JavaScript Object Notation). Каждый пакет телеметрии содержит уникальный идентификатор гидропонной "
        "установки (unit_id) и текущие считанные физические параметры раствора и климата."
    )
    add_p(
        "Пример JSON-документа, передаваемого с контроллера Arduino или программного симулятора в систему:"
    )
    add_code(
        '{\n'
        '    "unit_id": 1,\n'
        '    "temperature": 22.5,\n'
        '    "humidity": 65.0,\n'
        '    "ph_level": 6.2,\n'
        '    "ec_level": 1.4,\n'
        '    "water_level": 85.0,\n'
        '    "light_intensity": 5000.0,\n'
        '    "source": "arduino"\n'
        '}'
    )
    add_p(
        "В ответ на полученный запрос Django-сервер выполняет валидацию структуры JSON, проверку существования "
        "гидропонной установки в базе данных и типов переданных значений параметров. В случае успешной обработки "
        "сервер возвращает JSON-ответ со статусом HTTP 201 Created. В случае неверного формата данных возвращается "
        "HTTP 400 Bad Request с подробным текстовым описанием ошибки, что позволяет разработчику аппаратной части "
        "отлаживать сетевое взаимодействие."
    )

    # Глава 3. Проектирование базы данных и моделей
    add_h1("3. Проектирование базы данных и моделей", page_break=True)
    
    add_h2("3.1. Инфологическое и даталогическое проектирование")
    add_p(
        "Для организации реляционной структуры базы данных на этапе проектирования была построена инфологическая "
        "модель «Сущность-Связь» (Entity-Relationship diagram). Выделены ключевые сущности распределенной системы: "
        "Пользователи (операторы и администраторы), Гидропонные установки (объекты управления), Растения (культуры на "
        "конкретных установках), Показания датчиков (история телеметрии), Режимы работы (целевые диапазоны микроклимата), "
        "Назначения режимов (связующая сущность, фиксирующая временной период действия режима на установке), Оценки "
        "эффективности (обратная связь от оператора по результатам выращивания) и Уведомления (логируемые события)."
    )
    add_p("Связи между сущностями имеют следующие типы отношений:")
    add_list_item("«Пользователь» – «Гидропонная установка»: один ко многим (один администратор может создать несколько установок, у каждой установки есть создатель);", 1)
    add_list_item("«Гидропонная установка» – «Растение»: один ко многим (на одной установке может расти несколько видов растений или партий рассады в течение времени);", 2)
    add_list_item("«Гидропонная установка» – «Показание датчика»: один ко многим (одна установка генерирует периодические показания датчиков);", 3)
    add_list_item("«Гидропонная установка» – «Назначение режима»: один ко многим (для одной установки последовательно во времени назначаются различные режимы климата);", 4)
    add_list_item("«Назначение режима» – «Оценка эффективности»: один ко многим (для конкретного факта применения режима может быть оставлено несколько оценок по стадиям развития растения);", 5)
    add_list_item("«Пользователь» – «Уведомление»: один ко многим (каждое уведомление адресовано конкретному пользователю).", 6)

    add_h2("3.2. Описание Django-моделей данных")
    add_p(
        "Даталогическое проектирование реализовано в коде Django-приложений в виде ORM-классов. Использование Django ORM "
        "позволяет абстрагироваться от написания сырых SQL-запросов и автоматически генерировать схему таблиц в PostgreSQL "
        "с помощью миграций. Ниже приведено описание основных таблиц базы данных и соответствующих полей моделей."
    )
    
    # Таблица для CustomUser
    add_p("Таблица 1 — Описание структуры таблицы пользователей CustomUser (accounts_customuser)", bold=True, space_before=12)
    add_gost_table(
        ["Имя поля", "Тип данных в БД", "Описание / Ограничения", "Связи"],
        [
            ["id", "bigint", "Первичный ключ, автоинкремент", "–"],
            ["username", "varchar(150)", "Уникальный логин, обязательное поле", "–"],
            ["role", "varchar(10)", "Роль пользователя: admin / user", "–"],
            ["first_name", "varchar(150)", "Имя пользователя", "–"],
            ["last_name", "varchar(150)", "Фамилия пользователя", "–"],
            ["patronymic", "varchar(100)", "Отчество пользователя", "–"],
            ["phone", "varchar(20)", "Номер телефона", "–"],
            ["email", "varchar(254)", "Email адрес для отправки алертов", "–"],
            ["email_notifications", "boolean", "Флаг согласия на email-рассылку", "–"]
        ],
        [1.5, 1.5, 2.5, 1.0]
    )

    # Таблица для HydroponicUnit
    add_p("Таблица 2 — Структура таблицы гидропонных установок (greenhouse_hydroponicunit)", bold=True, space_before=18)
    add_gost_table(
        ["Имя поля", "Тип данных в БД", "Описание / Ограничения", "Связи"],
        [
            ["id", "bigint", "Первичный ключ, автоинкремент", "–"],
            ["name", "varchar(200)", "Название установки", "–"],
            ["description", "text", "Подробное описание системы", "–"],
            ["location", "varchar(200)", "Место размещения (корпус, комната)", "–"],
            ["unit_type", "varchar(10)", "Тип: nft / dwc / drip / wick / aero", "–"],
            ["is_active", "boolean", "Флаг активности установки", "–"],
            ["created_at", "timestamp with timezone", "Дата и время создания", "–"],
            ["created_by_id", "bigint", "Внешний ключ создателя установки", "accounts_customuser.id"]
        ],
        [1.5, 1.5, 2.5, 1.0]
    )

    # Таблица для SensorReading
    add_p("Таблица 3 — Структура таблицы показаний датчиков (greenhouse_sensorreading)", bold=True, space_before=18)
    add_gost_table(
        ["Имя поля", "Тип данных в БД", "Описание / Ограничения", "Связи"],
        [
            ["id", "bigint", "Первичный ключ, автоинкремент", "–"],
            ["unit_id", "bigint", "Внешний ключ гидропонной установки", "greenhouse_hydroponicunit.id"],
            ["timestamp", "timestamp with timezone", "Время снятия показания, индексируемое", "–"],
            ["temperature", "double precision", "Температура раствора (°C)", "–"],
            ["humidity", "double precision", "Влажность воздуха (%)", "–"],
            ["ph_level", "double precision", "Кислотность раствора (pH)", "–"],
            ["ec_level", "double precision", "Электропроводность (EC)", "–"],
            ["water_level", "double precision", "Уровень воды в резервуаре (%)", "–"],
            ["light_intensity", "double precision", "Освещенность (lux)", "–"],
            ["source", "varchar(10)", "Источник данных: arduino / simulator", "–"]
        ],
        [1.5, 1.5, 2.5, 1.0]
    )

    # Таблица для OperationMode
    add_p("Таблица 4 — Структура таблицы режимов выращивания (modes_operationmode)", bold=True, space_before=18)
    add_gost_table(
        ["Имя поля", "Тип данных в БД", "Описание / Ограничения", "Связи"],
        [
            ["id", "bigint", "Первичный ключ, автоинкремент", "–"],
            ["name", "varchar(200)", "Название режима (Проращивание, Цветение)", "–"],
            ["target_temp_min", "double precision", "Мин. температура раствора", "–"],
            ["target_temp_max", "double precision", "Макс. температура раствора", "–"],
            ["target_humidity_min", "double precision", "Мин. влажность воздуха", "–"],
            ["target_humidity_max", "double precision", "Макс. влажность воздуха", "–"],
            ["target_ph_min", "double precision", "Мин. уровень pH", "–"],
            ["target_ph_max", "double precision", "Макс. уровень pH", "–"],
            ["watering_interval", "integer", "Интервал полива в минутах", "–"],
            ["light_hours", "integer", "Количество часов освещения в сутки", "–"],
            ["is_system_default", "boolean", "Флаг базового системного режима", "–"]
        ],
        [1.5, 1.5, 2.5, 1.0]
    )

    # Глава 4. Разработка программных модулей
    add_h1("4. Разработка программных модулей", page_break=True)
    
    add_h2("4.1. Модуль авторизации и разделения прав доступа")
    add_p(
        "Модуль авторизации реализован в рамках Django-приложения `accounts`. Он переопределяет стандартную модель "
        "пользователя Django с помощью класса `CustomUser`, что позволило добавить поля для хранения отчества, "
        "номера мобильного телефона, роли пользователя и флага настройки email-оповещений. Для обеспечения "
        "безопасности пароли пользователей сохраняются в базе данных исключительно в захешированном виде по алгоритму "
        "PBKDF2 с солью (SHA-256)."
    )
    add_p(
        "Разграничение прав доступа реализовано на уровне прав и ролей (RBAC). Администратор имеет доступ ко всем "
        "представлениям CRUD (создание, чтение, обновление, удаление) для установок, растений и режимов. Обычный "
        "пользователь (оператор) может просматривать дашборд, назначать существующие режимы на установки и оставлять "
        "оценки. Для защиты представлений от несанкционированного доступа разработан декоратор `@role_required(role)` "
        "и класс-миксин для представлений на основе классов."
    )

    add_h2("4.2. Модуль управления гидропонными установками и агрорежимами")
    add_p(
        "Данный модуль (приложение `greenhouse` и `modes`) обеспечивает логику мониторинга и редактирования сущностей. "
        "Интерфейс дашборда опрашивает сервер по AJAX каждые 10 секунд с помощью JavaScript-скрипта. "
        "AJAX-запросы возвращают JSON-данные о последних показаниях датчиков, что позволяет обновлять карточки "
        "параметров без перезагрузки веб-страницы. Если параметр датчика превышает установленную норму активного режима, "
        "интерфейс динамически подсвечивает карточку оранжевым или красным цветом."
    )
    add_p(
        "В модуле `modes` реализована логика назначения режимов на установки. При назначении нового режима "
        "предыдущее активное назначение закрывается (в поле `ended_at` записывается текущее время). При удалении "
        "режима проверяется, чтобы он не был назначен на активную установку. Модуль также содержит форму оценки "
        "эффективности режима: оператор вводит числовую оценку от 1 до 10 и добавляет текстовые наблюдения о здоровье растений."
    )

    add_h2("4.3. Модуль аналитических отчетов и выгрузки данных")
    add_p(
        "Модуль отчетов (приложение `reports`) решает задачу распределенного анализа исторических данных. Он строит "
        "графики изменения показателей датчиков за выбранный временной интервал (день, неделя, месяц). Графики "
        "генерируются на стороне клиента с помощью JavaScript библиотеки Chart.js на основе JSON, отдаваемого сервером."
    )
    add_p("Для формирования твердой копии результатов работы теплицы разработаны две функции выгрузки:")
    add_list_item("Экспорт в Microsoft Excel – с использованием библиотеки `openpyxl` формируется файл `.xlsx` с полной таблицей измерений датчиков и метаданными установки. Ячейки с аномальными показаниями автоматически форматируются красным цветом.", 1)
    add_list_item("Экспорт в Adobe PDF – библиотека `reportlab` генерирует печатный многостраничный документ, содержащий титульный блок, сводную статистику по средним, минимальным и максимальным значениям каждого датчика за период, и перечень аномальных событий климата.", 2)

    add_h2("4.4. Модуль симуляции аппаратного обеспечения")
    add_p(
        "Для тестирования и отладки работы распределенной системы в отсутствие подключенного физического контроллера "
        "Arduino было разработано приложение `simulator`. Оно предоставляет оператору графическую панель, позволяющую "
        "выбрать конкретную установку, сценарий симуляции и запустить периодическую фоновую генерацию показаний датчиков."
    )
    add_p(
        "Симулятор использует математические модели для генерации реалистичного поведения датчиков. В нормальном режиме "
        "значения генерируются по закону синусоиды (имитирующей суточные колебания температуры и освещенности) с наложенным "
        "белым гауссовым шумом. В аварийных сценариях (например, «Перегрев») температура раствора линейно повышается "
        "на несколько градусов за шаг симуляции до достижения критического уровня, что позволяет проверить работу системы "
        "оповещений."
    )

    # Глава 5. Подробное тестирование системы
    add_h1("5. Подробное тестирование системы", page_break=True)
    
    add_h2("5.1. Модульные тесты (Unit testing)")
    add_p(
        "Модульное тестирование направлено на проверку работоспособности отдельных независимых компонентов "
        "программного обеспечения в изолированной среде. В веб-фреймворке Django модульные тесты пишутся на основе "
        "стандартной библиотеки `unittest` с расширениями от Django, которые автоматически создают и очищают "
        "временную тестовую базу данных PostgreSQL, исключая влияние тестов на реальные рабочие данные."
    )
    add_p("Они покрывают три основных направления:")
    add_list_item("Тестирование бизнес-логики моделей: проверка корректности стрового представления установок, корректного извлечения последнего замера датчика (get_latest_reading) и извлечения текущего назначенного агрорежима климата (get_active_mode).", 1)
    add_list_item("Тестирование валидации форм: проверка поведения формы создания гидропонной установки (HydroponicUnitForm) при пустом названии и проверка формы посадки растений (PlantForm) при попытке указать будущую дату посадки (что запрещено бизнес-логикой).", 2)
    add_list_item("Тестирование REST API приема телеметрии: проверка корректности возвращаемых HTTP-кодов при отправке различных вариантов JSON-запросов (сломанная структура JSON, отсутствие обязательных полей, неверные типы данных, несуществующий ID установки и корректное внесение замера в базу данных с генерацией алертов).", 3)
    
    add_p(
        "Запуск тестов осуществляется из консоли командой: `python manage.py test`. Результат выполнения "
        "тестового набора демонстрирует прохождение всех 15 тестов без ошибок, что гарантирует базовую "
        "стабильность разработанного программного обеспечения."
    )

    add_h2("5.2. Тестирование по методу «Черного ящика»")
    add_p(
        "Тестирование по методу «черного ящика» (Black-box testing) основывается исключительно на внешних требованиях к "
        "системе и спецификации ее интерфейсов, без анализа внутренней программной реализации модулей. Ключевыми методами "
        "проектирования тестов здесь являются разбиение на классы эквивалентности (Equivalence Partitioning) и "
        "анализ граничных значений (Boundary Value Analysis)."
    )
    add_p("При тестировании API приема телеметрии датчиков были выделены следующие классы эквивалентности для числовых параметров телеметрии (на примере датчика уровня pH раствора, нормальные границы которого по умолчанию составляют от 5.5 до 6.5):")
    add_list_item("Класс 1 (Значения ниже нормы): диапазон [0.0; 5.5). Ожидаемый результат: данные принимаются, в БД создается запись телеметрии, создается аварийное оповещение о низком pH, отправляется email.", 1)
    add_list_item("Класс 2 (Нормальный диапазон): диапазон [5.5; 6.5]. Ожидаемый результат: данные принимаются, создается запись в БД, аварийные оповещения отсутствуют.", 2)
    add_list_item("Класс 3 (Значения выше нормы): диапазон (6.5; 14.0]. Ожидаемый результат: данные принимаются, в БД создается запись телеметрии, создается аварийное оповещение о высоком pH, отправляется email.", 3)
    add_list_item("Класс 4 (Недопустимые физические значения): значения < 0.0 или > 14.0. Ожидаемый результат: HTTP 400 Bad Request, ошибка валидации (физические границы шкалы pH).", 4)
    
    add_p(
        "Анализ граничных значений проверяет поведение системы на стыках классов эквивалентности. Для уровня pH "
        "критическими точками тестирования являются: 0.0, 5.49, 5.5, 6.5, 6.51, 14.0. Проведенное функциональное "
        "тестирование подтвердило точное срабатывание алгоритмов контроля границ."
    )
    add_p(
        "Ниже приведена таблица тестовых сценариев функционального тестирования интерфейсов системы."
    )
    
    # Таблица тестов черного ящика
    add_p("Таблица 5 — Результаты функционального тестирования по методу «Черного ящика»", bold=True, space_before=12)
    add_gost_table(
        ["ID", "Сценарий тестирования", "Входные данные", "Ожидаемый результат", "Статус"],
        [
            ["TC-01", "Авторизация с верными данными", "Логин: admin, пароль: admin123", "Успешный вход, перенаправление на дашборд", "Успешно"],
            ["TC-02", "Авторизация с неверным паролем", "Логин: admin, пароль: wrongpass", "Ошибка 'Неверный логин или пароль'", "Успешно"],
            ["TC-03", "Добавление установки без имени", "Имя: [пусто], Локация: Секция А", "Блокировка отправки формы, подсветка поля", "Успешно"],
            ["TC-04", "Ввод будущей даты посадки растения", "Дата: Текущая + 5 дней", "Ошибка валидации формы 'Дата не может быть в будущем'", "Успешно"],
            ["TC-05", "Прием корректного JSON через API", "JSON с unit_id=1, temp=22.5, pH=6.0", "HTTP 201 Created, запись сохранена в PostgreSQL", "Успешно"],
            ["TC-06", "Прием JSON с неверным типом поля", "JSON с temp='двадцать два градуса'", "HTTP 400 Bad Request, текстовое описание ошибки", "Успешно"],
            ["TC-07", "Превышение нормы температуры", "JSON с temp=32.0 (норма до 28.0)", "HTTP 201 Created, создание Notification 'alert'", "Успешно"],
            ["TC-08", "Выгрузка отчета Excel без данных", "Период, в котором нет замеров", "Файл скачивается, содержит пустую таблицу", "Успешно"]
        ],
        [0.6, 2.0, 1.8, 2.0, 0.8]
    )

    add_h2("5.3. Тестирование по методу «Белого ящика»")
    add_p(
        "Тестирование по методу «белого ящика» (White-box testing) ориентировано на анализ внутренней структуры исходного "
        "кода программы. Тестировщик имеет полный доступ к исходному коду и проектирует тестовые сценарии с целью "
        "обеспечения максимального покрытия операторов (Statement Coverage) и покрытия ветвлений (Branch Coverage) "
        "управляющего графа программы."
    )
    add_p(
        "Объектом анализа «белого ящика» в нашей распределенной системе выступает функция приема телеметрии "
        "`receive_sensor_data` в файле api.py. "
        "Данная функция обрабатывает входящий сетевой трафик от датчиков и содержит разветвленную логику валидации и "
        "контроля отклонений. Построим текстовый управляющий граф (Control Flow Graph) для этой функции, отражающий ключевые "
        "узлы ветвления кода."
    )
    
    add_p("Управляющий граф (Control Flow Graph) функции receive_sensor_data:")
    add_code(
        '[Начало: Получение HTTP Request]\n'
        '       |\n'
        '       v\n'
        '[Узел 1: try-except парсинга JSON]\n'
        '  |       \\\n'
        '  | (OK)   \\ (JSONDecodeError/ValueError)\n'
        '  v         v\n'
        '  |       [Узел 1-ERR: Return 400 "Некорректный JSON"]\n'
        '  |\n'
        '[Узел 2: Проверка обязательных полей]\n'
        '  |       \\\n'
        '  | (OK)   \\ (Поля отсутствуют)\n'
        '  v         v\n'
        '  |       [Узел 2-ERR: Return 400 "Отсутствуют поля"]\n'
        '  |\n'
        '[Узел 3: try-except получения HydroponicUnit из БД]\n'
        '  |       \\\n'
        '  | (OK)   \\ (DoesNotExist)\n'
        '  v         v\n'
        '  |       [Узел 3-ERR: Return 404 "Установка не найдена"]\n'
        '  |\n'
        '[Узел 4: try-except валидации типов float]\n'
        '  |       \\\n'
        '  | (OK)   \\ (TypeError/ValueError)\n'
        '  v         v\n'
        '  |       [Узел 4-ERR: Return 400 "Некорректные числа"]\n'
        '  |\n'
        '[Узел 5: Создание SensorReading в БД]\n'
        '  |\n'
        '  v\n'
        '[Узел 6: Вызов _check_ranges_and_notify()]\n'
        '  |\n'
        '  v\n'
        '[Конец: Return 201 "Данные сохранены"]'
    )
    
    add_p("Для достижения 100%-го покрытия ветвлений и операторов функции receive_sensor_data необходимо спроектировать тесты, проходящие по всем возможным путям управляющего графа:")
    add_list_item("Путь 1: Проходит через узел 1 по ветке исключения. Входные данные: сырая строка, не являющаяся JSON. Операторы возврата 400 покрыты. Тест: test_api_invalid_json.", 1)
    add_list_item("Путь 2: Проходит узел 1 успешно, но на узле 2 сворачивает на ветку ошибки. Входные данные: корректный JSON, но без поля temperature. Покрыт возврат 400. Тест: test_api_missing_fields.", 2)
    add_list_item("Путь 3: Проходит узлы 1 и 2 успешно, но на узле 3 не находит запись установки в БД. Входные данные: JSON с unit_id = 999. Покрыт оператор возврата HTTP 404. Тест: test_api_unit_not_found.", 3)
    add_list_item("Путь 4: Проходит узлы 1, 2, 3 успешно, но падает на конвертации типов в узле 4. Входные данные: JSON с humidity = 'высокая'. Покрыт возврат HTTP 400. Тест: test_api_invalid_float.", 4)
    add_list_item("Путь 5: Успешно проходит все проверки (узлы 1-4), выполняет запись в БД в узле 5 и осуществляет переход в функцию анализа диапазонов. Входные данные: полностью валидный JSON. Покрывает успешный возврат HTTP 201. Тесты: test_api_success_within_range и test_api_success_out_of_range_alert.", 5)
    
    add_p("Вспомогательная функция _check_ranges_and_notify также была подвергнута анализу управляющего графа для покрытия всех логических ветвей сравнения параметров. Тестовые случаи проверяют прохождение условий:")
    add_list_item("Ветвь A (Нет активного режима): установка существует, но для нее не задано активное назначение режима. Функция выполняет возврат (return) в самом начале, не обращаясь к датчикам.", 1)
    add_list_item("Ветвь B (Показатели в норме): режим назначен, показания лежат строго внутри интервалов. Массив отклонений alerts остается пустым, функция завершается без создания записей оповещений в БД.", 2)
    add_list_item("Ветвь C (Показатели нарушены): параметры выходят за границы. Выполняется проход по телу условий, формируется текстовая строка нарушения, создается запись Notification и отправляется email. Данная ветка полностью покрывается тестовым сценарием test_api_success_out_of_range_alert.", 3)

    # Глава 6. Руководство пользователя
    add_h1("6. Руководство пользователя", page_break=True)
    add_p(
        "Распределенная информационная система управления теплицей предоставляет оператору удобный графический веб-интерфейс, "
        "доступный с любого устройства через браузер. Для взаимодействия с системой выполните следующие шаги:"
    )
    add_list_item("Авторизация в системе. Откройте в браузере адрес сервера. Вы будете перенаправлены на страницу входа. Введите логин и пароль. Для демонстрации используйте встроенные учетные записи: для администратора (логин: admin, пароль: admin123) или для обычного оператора (логин: user, пароль: user123).", 1)
    
    add_figure_placeholder(
        "Рисунок 2 – Окно авторизации пользователя в системе (accounts/login.html)",
        "Сделайте скриншот формы входа в систему и вставьте его сюда."
    )

    add_list_item("Главный дашборд теплицы. После успешного входа открывается панель мониторинга. Здесь отображаются все активные гидропонные установки в виде карточек. Внутри каждой карточки выводятся последние полученные показания датчиков, название активного режима и стадия роста посаженных растений. Карточки обновляются автоматически каждые 10 секунд.", 2)
    
    add_figure_placeholder(
        "Рисунок 3 – Главная панель мониторинга (Дашборд) распределенной системы",
        "Сделайте скриншот страницы Дашборда (dashboard.html) с активными карточками установок."
    )

    add_list_item("Управление режимами климата. В разделе меню «Режимы» администратор может добавлять новые агрорежимы, указывая границы параметров. Оператор может перейти на страницу установки, нажать кнопку «Назначить режим» и выбрать подходящий режим из выпадающего списка. Также на этой странице доступна форма отправки оценки эффективности текущего режима с текстовыми примечаниями.", 3)
    
    add_figure_placeholder(
        "Рисунок 4 – Интерфейс назначения агрономического режима выращивания на установку",
        "Сделайте скриншот страницы назначения режима (modes/modeassignment_form.html) или списка режимов."
    )

    add_list_item("Симулятор датчиков. Для тестирования перейдите в раздел «Симулятор» (доступен администраторам). Выберите гидропонную установку, укажите сценарий симуляции (например, «Перегрев») и нажмите кнопку «Запустить». Симулятор начнет с интервалом в несколько секунд отправлять сгенерированные пакеты данных через API. Вы увидите появление алертов в правом верхнем углу экрана и в разделе уведомлений.", 4)
    
    add_figure_placeholder(
        "Рисунок 5 – Панель управления симулятором датчиков Arduino",
        "Сделайте скриншот интерфейса панели управления симулятором (simulator/control_panel.html)."
    )

    add_list_item("Формирование аналитических отчетов. Перейдите в раздел меню «Отчеты». Выберите интересующую установку, задайте период времени с помощью календаря и нажмите кнопку «Сформировать». На экране появятся интерактивные графики показателей. Для скачивания документов нажмите кнопку «Экспорт в Excel» или «Экспорт в PDF». Файлы сохранятся в вашу папку загрузок.", 5)
    
    add_figure_placeholder(
        "Рисунок 6 – Страница аналитических отчетов с кнопками экспорта файлов",
        "Сделайте скриншот страницы отчетов (reports/report_dashboard.html) с графиками."
    )

    # Глава 7. Руководство программиста
    add_h1("7. Руководство программиста", page_break=True)
    
    add_h2("7.1. Системные требования и зависимости")
    add_p(
        "Для развертывания и поддержки программного бэкенда распределенной системы управления умной теплицей "
        "сервер должен отвечать следующим требованиям:"
    )
    add_list_item("Операционная система: Windows 10/11, Linux (Ubuntu 20.04+, Debian 11+), macOS;")
    add_list_item("Интерпретатор языка: Python версии 3.10 и выше;")
    add_list_item("Система управления базами данных: PostgreSQL версии 14 и выше;")
    add_list_item("Свободное дисковое пространство: не менее 500 МБ;")
    add_list_item("Сетевое подключение: наличие статического IP-адреса или доменного имени для приема входящих HTTP-запросов от Arduino.")

    add_p(
        "Основные внешние библиотеки и зависимости проекта описаны в файле requirements.txt и включают:"
    )
    add_list_item("Django==4.2.30 (или совместимая 5.x) – базовый веб-фреймворк;")
    add_list_item("psycopg (psycopg3) или psycopg2-binary – драйвер для подключения к СУБД PostgreSQL;")
    add_list_item("openpyxl – библиотека для программной генерации электронных таблиц Excel;")
    add_list_item("reportlab – библиотека для формирования документов PDF;")
    add_list_item("django-crispy-forms и crispy-bootstrap5 – модули стилизации веб-форм.")

    add_h2("7.2. Установка, настройка и запуск системы")
    add_p("Для развертывания проекта в локальной среде разработки выполните следующие команды по шагам:")
    add_list_item("Склонируйте репозиторий с исходным кодом проекта умной теплицы.", 1)
    add_list_item("Создайте изолированное виртуальное окружение и активируйте его:", 2)
    add_code(
        'python -m venv .venv\n'
        '# Для Windows:\n'
        '.venv\\Scripts\\activate\n'
        '# Для Linux/macOS:\n'
        'source .venv/bin/activate'
    )
    add_list_item("Установите все необходимые программные библиотеки:", 3)
    add_code(
        'pip install -r requirements.txt'
    )
    add_list_item("Создайте базу данных в PostgreSQL с именем smartgreenhouse. В файле настроек config/settings.py укажите параметры подключения (пользователь, пароль, хост и порт базы данных).", 4)
    add_list_item("Примените миграции для автоматического создания структуры таблиц в базе данных:", 5)
    add_code(
        'python manage.py migrate'
    )
    add_list_item("Загрузите демонстрационные данные (создает администратора admin/admin123, пользователя user/user123, режимы климата и историю телеметрии за 30 дней) с помощью встроенной команды:", 6)
    add_code(
        'python manage.py load_demo'
    )
    add_list_item("Для настройки отправки email-оповещений задайте переменные окружения операционной системы:", 7)
    add_code(
        '# Windows PowerShell:\n'
        '$env:EMAIL_HOST_USER="your_email@gmail.com"\n'
        '$env:EMAIL_HOST_PASSWORD="your_app_password"\n'
        '# Linux/macOS Bash:\n'
        'export EMAIL_HOST_USER="your_email@gmail.com"\n'
        'export EMAIL_HOST_PASSWORD="your_app_password"'
    )
    add_list_item("Запустите веб-сервер разработки Django. На Windows для корректной поддержки UTF-8 кодировки принудительно передайте флаг -X utf8 интерпретатору:", 8)
    add_code(
        'python -X utf8 manage.py runserver'
    )
    
    add_p(
        "После запуска сервер начнет принимать соединения по адресу http://127.0.0.1:8000/. Для запуска тестов "
        "выполните команду: `python -X utf8 manage.py test`."
    )

    # Заключение
    add_h1("Заключение", page_break=True)
    add_p(
        "В ходе выполнения курсовой работы была успешно спроектирована и реализована распределенная информационная система "
        "управления умной теплицей на базе веб-фреймворка Django и СУБД PostgreSQL. Данная система обеспечивает надежный сбор, "
        "долгосрочное структурированное хранение и визуальный мониторинг показателей датчиков гидропоники в режиме реального времени."
    )
    add_p("Основные результаты проведенной работы:")
    add_list_item("Проведен системный анализ предметной области и сформированы функциональные требования к программно-аппаратным модулям;", 1)
    add_list_item("Спроектирована архитектура распределенного сетевого взаимодействия на основе протокола HTTP и обмена JSON-пакетами;", 2)
    add_list_item("Разработана и успешно развернута реляционная база данных PostgreSQL с индексацией временных рядов телеметрии;", 3)
    add_list_item("Реализованы модули авторизации с разделением ролей, управления установками, назначения агрорежимов климата и программной симуляции оборудования;", 4)
    add_list_item("Создана подсистема аналитической отчетности с экспортом статистических данных в Excel и PDF, а также реализовано моментальное оповещение администраторов по электронной почте при нарушении климатических норм;", 5)
    add_list_item("Проведено всестороннее модульное и интеграционное тестирование системы, позволившее подтвердить надежность и стабильность работы веб-сервиса и API.", 6)
    
    add_p(
        "Разработанная информационная система обладает модульностью и масштабируемостью, что позволяет в будущем "
        "легко интеграцию новых типов датчиков, расширение функционала симулятора аномалий и добавление алгоритмов "
        "машинного обучения для прогнозирования заболеваний растений на основе истории изменения климатических параметров."
    )

    # Список литературы
    add_h1("Список литературы", page_break=True)
    add_list_item(
        "Таненбаум, Э. Распределенные системы. Принципы и парадигмы / Э. Таненбаум, М. ван Стеен. – СПб. : Питер, 2021. – 960 с.",
        1
    )
    add_list_item(
        "Дронов, В. А. Django 4. Практика создания веб-сайтов на Python / В. А. Дронов. – СПб. : БХВ-Петербург, 2023. – 752 с.",
        2
    )
    add_list_item(
        "Ньюмен, С. Создание микросервисов. Распределенная архитектура / С. Ньюмен. – СПб. : Питер, 2022. – 624 с.",
        3
    )
    add_list_item(
        "Хокинс, К. PostgreSQL 14. Оптимизация производительности / К. Хокинс. – М. : ДМК Пресс, 2022. – 380 с.",
        4
    )
    add_list_item(
        "Кох, Р. Тестирование программного обеспечения. Базовый курс / Р. Кох. – М. : Вильямс, 2020. – 288 с.",
        5
    )

    # Приложение А. Ссылка на репозиторий проекта (Листинг удален по запросу)
    add_h1("Приложение А. Ссылка на репозиторий проекта", page_break=True)
    
    add_p(
        "В данном приложении приводится ссылка на репозиторий с исходным кодом распределенной "
        "информационной системы управления умной теплицей «SmartGreenhouse Control»."
    )
    add_p(
        "Репозиторий содержит полный исходный код веб-приложения на Django, конфигурационные "
        "файлы настроек, программные модули сбора данных с датчиков (REST API), модули аналитических отчетов, "
        "симулятор аппаратного обеспечения, а также разработанные автоматические тесты."
    )
    
    add_p("Таблица 6 — Ссылка на репозиторий проекта", bold=True, space_before=12)
    add_gost_table(
        ["Наименование проекта", "Ссылка на репозиторий проекта"],
        [
            ["SmartGreenhouse Control (Django & PostgreSQL)", "https://github.com/QuietPanic/smartgreenhouse"]
        ],
        [3.0, 3.59]
    )

    # ================= Копируем свойства разделов из шаблона =================
    # Переносим свойства разделов из doc_src в doc
    # doc.sections[0] -> doc_src.sections[0]
    # doc.sections[1] -> doc_src.sections[1]
    # doc.sections[2] -> doc_src.sections[2]
    for idx in range(3):
        if idx < len(doc.sections) and idx < len(doc_src.sections):
            copy_section_properties(doc_src.sections[idx], doc.sections[idx])

    # Удаляем курсив из всего документа
    strip_all_italics(doc)

    # Сохранение документа
    output_dir = r"M:\Практика\Курсач\3 курс\РСОД"
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "ПЗ.docx")
    doc.save(output_path)
    print(f"REPORT GENERATED SUCCESSFULLY: {output_path}")

if __name__ == "__main__":
    create_document()
