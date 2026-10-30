"""Импорт студентов из CSV/XLSX для приложения «Канцлер».

Поддерживаются два способа сопоставления колонок файла с полями БД:
  * по каноническим именам колонок (o_surname, o_course, ...) — удобно
    для файлов, выгруженных нашим же экспортом;
  * по русским подписям полей (FIELD_LABELS) — удобно для «человеческих»
    таблиц (Фамилия, Имя, Курс, ...).

Блоки данных:
  * csv   — стандартная библиотека (кодировка utf-8-sig/utf-8/cp1251,
            разделитель ; или , определяется автоматически);
  * xlsx  — openpyxl (опциональная зависимость, импортируется лениво).

Каждая строка проходит через database.validate_student_data(); невалидные
строки НЕ пишутся — они возвращаются в отчёте об ошибках.
"""

import csv
import io
import os


def _norm_header(name: str) -> str:
    return (name or "").strip().lower().replace("\ufeff", "")


def _column_map(headers):
    """Заголовки -> {индекс: колонка_БД}; неизвестные колонки пропускаются."""
    import database as db

    by_label = {}
    for col, label in db.FIELD_LABELS.items():
        by_label.setdefault(_norm_header(label), col)
    known = {_norm_header(c) for c in db.STUDENT_COLUMNS}

    mapping = {}
    for idx, h in enumerate(headers):
        key = _norm_header(h)
        if not key:
            continue
        if key == "№":
            mapping[idx] = "id"          # экспортный заголовок id
        elif key in known:
            mapping[idx] = key
        elif key in by_label:
            mapping[idx] = by_label[key]
    return mapping


def _clean_value(column: str, value) -> str:
    """Приводит значение ячейки к строке для записи в БД.

    Вещественные числа из XLSX (Excel хранит всё как float) превращаем
    обратно в целые: 25.0 -> '25'. Даты datetime -> ISO (ГГГГ-ММ-ДД).
    """
    if value is None:
        return ""
    text = str(value).strip()
    if isinstance(value, float) and column in ("id",) | db_int_fields():
        if value.is_integer():
            text = str(int(value))
    return text


def db_int_fields():
    from db_schema import INTEGER_FIELDS
    return set(INTEGER_FIELDS)


def _read_csv_rows(path: str):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:  # pragma: no cover
        raise ValueError("Не удалось определить кодировку CSV-файла.")
    delimiter = ";" if text.count(";") >= text.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [r for r in reader if any((c or "").strip() for c in r)]
    if not rows:
        raise ValueError("Файл пуст или не содержит строк данных.")
    return rows[0], rows[1:]


def _read_xlsx_rows(path: str):
    try:
        from openpyxl import load_workbook
    except ImportError as ex:  # pragma: no cover
        raise RuntimeError(
            "Для импорта XLSX установите openpyxl: pip install openpyxl"
        ) from ex
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = []
    for row in ws.iter_rows(values_only=True):
        cells = ["" if c is None else (c.strftime("%Y-%m-%d")
                                       if hasattr(c, "strftime") else c)
                 for c in row]
        if any(str(c).strip() for c in cells):
            rows.append(cells)
    wb.close()
    if not rows:
        raise ValueError("Лист пуст или не содержит строк данных.")
    return rows[0], rows[1:]


def read_file(path: str):
    """Читает файл и возвращает (заголовки, строки)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        return _read_csv_rows(path)
    if ext == ".xlsx":
        return _read_xlsx_rows(path)
    raise ValueError(f"Неподдерживаемый формат файла: {ext or 'без расширения'} "
                     "(ожидается .csv или .xlsx)")


def parse_students(path: str):
    """Разбирает файл без записи. Возвращает (records, errors).

    records — список словарей {колонка: значение}; errors — список строк
    вида "строка N: ..." (невалидные или пустые после маппинга записи).
    """
    import database as db

    headers, body = read_file(path)
    mapping = _column_map(headers)
    mapped_cols = set(mapping.values())
    if not mapped_cols:
        raise ValueError(
            "В файле не найдено ни одного распознаваемого столбца "
            "(нужны как минимум «Фамилия», «Имя» или «Курс»).")
    missing_required = [f for f in db._NOT_NULL_FIELDS if f not in mapped_cols]
    if missing_required:
        names = ", ".join(db.FIELD_LABELS.get(f, f) for f in missing_required)
        raise ValueError(f"В файле отсутствуют обязательные столбцы: {names}.")

    records, errors = [], []
    for i, values in enumerate(body, start=2):   # строка 1 — заголовки
        rec = {}
        for idx, column in mapping.items():
            if idx < len(values):
                cleaned = _clean_value(column, values[idx])
                if cleaned != "":
                    rec[column] = cleaned
        errs = db.validate_student_data(rec)
        if errs:
            shown = "; ".join(errs[:3])
            who = rec.get("o_surname") or "?"
            errors.append(f"строка {i} («{who}»): {shown}")
        else:
            records.append(rec)
    return records, errors


def import_file(path: str, dry_run: bool = True):
    """Импортирует студентов из CSV/XLSX.

    dry_run=True — только разбор и валидация (ничего не пишется).
    Возвращает dict: {"total": строк в файле, "added": записано,
                      "errors": [описание...]} — при dry_run ключа
                      "added" нет.
    """
    import database as db

    records, errors = parse_students(path)
    result = {"total": len(records) + len(errors), "errors": errors}
    if dry_run:
        return result
    added = 0
    for rec in records:
        db.add_student(rec)
        added += 1
    result["added"] = added
    return result
