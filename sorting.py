"""Опциональная «человеческая» кириллическая сортировка (PyICU).

SQLite умеет сравнивать строки только побайтово (BINARY) или по латинскому
NOCASE, поэтому порядок «А-Я» для кириллицы без расширения недостижим.
Если установлен PyICU (pip install PyICU; требует системной библиотеки ICU),
мы регистрируем в SQLite collation ``ru_human`` на основе ICU Collator с
локали ru — сортировка становится естественной: регистронезависимой,
с корректной обработкой Ё/ё (в русской алфавитной традиции ё приравнивается
к Е и идёт сразу после неё).

Модуль полностью безопасен при отсутствии PyICU: has_icu() возвращает False,
register_collation() ничего не делает, а слой БД (database.py) использует
фолбэк lower_ru().

Использование:
    import sorting
    sorting.register_collation(sqlite3_connection)   # добавит COLLATE ru_human
    sorting.order_by_clause("o_surname")             # "o_surname COLLATE ru_human"
                                                     # или "" если ICU недоступен
"""

import sqlite3

_COLLATION_NAME = "ru_human"

try:  # опциональная зависимость
    import icu  # type: ignore
    _ICU_AVAILABLE = True
except ImportError:  # pragma: no cover - зависит от окружения
    icu = None
    _ICU_AVAILABLE = False


def has_icu() -> bool:
    """True, если PyICU импортирован и готов к работе."""
    return _ICU_AVAILABLE


def make_cmp():
    """Возвращает функцию сравнения строк через ICU Collator (locale ru).

    При недоступности PyICU — None.
    """
    if not _ICU_AVAILABLE:
        return None
    coll = icu.Collator.createInstance(icu.Locale("ru"))
    coll.setStrength(icu.Collator.SECONDARY)          # игнорирует регистр

    def cmp(a, b):
        return coll.compare("" if a is None else str(a),
                            "" if b is None else str(b))

    return cmp


def register_collation(conn: sqlite3.Connection) -> bool:
    """Регистрирует COLLATE ru_human в соединении. True, если удалось."""
    cmp = make_cmp()
    if cmp is None:
        return False
    try:
        conn.create_collation(_COLLATION_NAME, cmp)
        return True
    except Exception:  # pragma: no cover
        return False


def order_by_clause(column: str) -> str:
    """SQL-фрагмент «COLLATE ru_human» либо пустая строка (фолбэк BINARY)."""
    return f"{column} COLLATE {_COLLATION_NAME}" if _ICU_AVAILABLE else column
