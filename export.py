"""Экспорт списка студентов в XLSX и PDF для приложения «Канцлер».

Зависимости опциональны и проверяются при вызове (а не при импорте),
чтобы приложение запускалось и без них:
  * openpyxl — .xlsx;
  * fpdf2    — .pdf (с кириллицей через встроенный шрифт DejaVuSans).

Оба формата используют один и тот же набор столбцов и подписи из
database.FIELD_LABELS, что и CSV-экспорт.
"""

import os

# Столбцы для «документных» выгрузок (шире, чем CSV): ФИО + ключевые реквизиты.
XLSX_PDF_COLUMNS = [
    "id", "o_surname", "o_name", "o_lastname", "o_gender", "o_age",
    "o_course", "o_group_name", "o_date_of_birth", "o_place_of_birth",
    "o_citizenship", "kontact_residential_address", "kontact_number",
    "kontact_email", "ld_inn", "ld_snils", "ld_oms",
    "ld_education_level", "ld_education_name_given",
    "if_family_composition", "rd_other_info",
]


def _headers(columns=None):
    import database as db
    cols = list(columns) if columns else XLSX_PDF_COLUMNS
    return ["№" if c == "id" else db.FIELD_LABELS.get(c, c) for c in cols]


def _row_values(row, columns=None):
    cols = list(columns) if columns else XLSX_PDF_COLUMNS
    return ["" if row[c] is None else str(row[c]) for c in cols]


def _resolve_columns(columns):
    """Пользовательский набор колонок или стандартный XLSX_PDF_COLUMNS."""
    return list(columns) if columns else list(XLSX_PDF_COLUMNS)


def export_students_xlsx(path: str, rows, columns=None) -> int:
    """Выгружает переданные строки (sqlite3.Row) в .xlsx. Возвращает число строк."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError as ex:  # pragma: no cover
        raise RuntimeError(
            "Для экспорта в XLSX установите openpyxl: pip install openpyxl"
        ) from ex

    wb = Workbook()
    ws = wb.active
    ws.title = "Студенты"
    cols = _resolve_columns(columns)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="1F4E79")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for col_idx, title in enumerate(_headers(cols), start=1):
        cell = ws.cell(row=1, column=col_idx, value=title)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center

    for r_idx, row in enumerate(rows, start=2):
        for c_idx, value in enumerate(_row_values(row, cols), start=1):
            ws.cell(row=r_idx, column=c_idx, value=value)

    # автоширина (ограниченная), чтобы таблица читалась
    for c_idx in range(1, len(cols) + 1):
        letter = get_column_letter(c_idx)
        longest = max(
            [len(str(ws.cell(row=r, column=c_idx).value or ""))
             for r in range(1, min(ws.max_row, 200) + 1)] or [8])
        ws.column_dimensions[letter].width = min(max(longest + 2, 8), 42)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)
    return len(rows)


def _get_dejavu_path(style: str = ""):
    """Ищем ttf-шрифт с кириллицей в типичных местах (fpdf2 по умолчанию latin-1).

    style: "" (обычное) или "Bold". Возвращает путь к файлу или None.
    """
    suffix = "-Bold" if style == "B" else ""
    candidates = [
        f"/usr/share/fonts/truetype/dejavu/DejaVuSans{suffix}.ttf",
        f"/usr/share/fonts/dejavu/DejaVuSans{suffix}.ttf",
        f"/usr/share/fonts/TTF/DejaVuSans{suffix}.ttf",
        f"/Library/Fonts/DejaVuSans{suffix}.ttf",
        os.path.expandvars(rf"%WINDIR%\Fonts\DejaVuSans{suffix}.ttf"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def export_students_pdf(path: str, rows, title: str = "Список студентов",
                       columns=None) -> int:
    """Выгружает строки в альбомный (landscape) PDF. Возвращает число строк."""
    try:
        from fpdf import FPDF
        from fpdf.enums import XPos, YPos
    except ImportError as ex:  # pragma: no cover
        raise RuntimeError(
            "Для экспорта в PDF установите fpdf2: pip install fpdf2"
        ) from ex

    cols = _resolve_columns(columns)

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    font_path = _get_dejavu_path()
    bold_path = _get_dejavu_path("B")
    if font_path:
        pdf.add_font("DejaVu", "", font_path)
        pdf.add_font("DejaVu", "B", bold_path or font_path)
        family = "DejaVu"
    else:  # фолбэк без кириллицы — только латиница останется читаемой
        family = "Helvetica"

    pdf.set_font(family, "B", 14)
    pdf.cell(0, 8, title, new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_font(family, "", 9)
    pdf.set_text_color(90, 90, 90)
    import datetime
    pdf.cell(0, 6,
             f"Дата формирования: {datetime.date.today():%d.%m.%Y}   "
             f"Записей: {len(rows)}",
             new_x=XPos.LEFT, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    headers = _headers(cols)
    ncols = len(headers)
    usable = pdf.w - pdf.l_margin - pdf.r_margin
    col_w = usable / ncols

    def header_row():
        pdf.set_font(family, "B", 7.5)
        pdf.set_fill_color(31, 78, 121)
        pdf.set_text_color(255, 255, 255)
        for h in headers:
            pdf.cell(col_w, 8, h[:28], border=1, fill=True, align="C")
        pdf.ln()
        pdf.set_font(family, "", 7.5)
        pdf.set_text_color(0, 0, 0)

    header_row()
    for i, row in enumerate(rows):
        if i and i % 40 == 0:      # повторяем шапку на каждой «странице»
            header_row()
        for value in _row_values(row, cols):
            text = str(value)
            if len(text) > 24:
                text = text[:23] + "…"
            pdf.cell(col_w, 6, text, border=1)
        pdf.ln()

    pdf.output(path)
    return len(rows)
