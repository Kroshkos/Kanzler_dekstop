"""Слой доступа к базе данных приложения «Канцлер».

Все запросы параметризованы; имена колонок берутся только из
канонического списка db_schema.STUDENT_COLUMNS (SQL-инъекции через
названия полей исключены). Пароли пользователей хранятся в виде
PBKDF2-хешей.
"""

import hashlib
import hmac
import os
import re
import sqlite3

from db_schema import (
    INTEGER_FIELDS,
    NOT_NULL_STUDENT_FIELDS,
    SCHEMA_STUDENTS,
    SCHEMA_USERS,
    STUDENT_COLUMNS,
    migrate_db,
)
import sorting

# ---------------------------------------------------------------------------
# Путь к БД: по умолчанию рядом с этим файлом (не зависит от cwd).
# Можно переопределить переменной окружения KANZLER_DB или DB_PATH.
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("KANZLER_DB") or os.environ.get("DB_PATH") \
    or os.path.join(BASE_DIR, "kanzler.db")

_IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9_]*$")
assert all(_IDENTIFIER_RE.match(c) for c in STUDENT_COLUMNS)

_NOT_NULL_FIELDS = NOT_NULL_STUDENT_FIELDS

# Числовые поля — единый источник правды в db_schema.INTEGER_FIELDS.
_INTEGER_FIELDS = INTEGER_FIELDS

_USE_ICU = sorting.has_icu()   # PyICU опционален: без него фолбэк lower_ru


# Параметры хеширования паролей. Поддерживаются два формата stored-значения:
#   новый:  pbkdf2_sha256$<итерации>$<соль hex>$<хеш hex>
#   старый: <соль hex>$<хеш hex>         (100 000 итераций, для совместимости)
PBKDF2_ITERATIONS = 600_000


def connect_to_db() -> sqlite3.Connection:
    """Возвращает соединение с row_factory=sqlite3.Row.

    Если PyICU недоступен, на каждом соединении регистрируется Python-функция
    lower_ru (полный Unicode-lower для кириллицы) — она используется в поиске
    и «человеческой» сортировке (ORDER BY).
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if not _USE_ICU:
        conn.create_function("lower_ru", 1, _lower_ru)
    return conn


# ---------------------------------------------------------------------------
# Инициализация и миграция
# ---------------------------------------------------------------------------
def init_db() -> list[str]:
    """Создаёт таблицы (если нужно) и выполняет безопасную миграцию схемы.

    Возвращает список выполненных действий миграции (пустой, если всё уже ок).
    """
    with connect_to_db() as conn:
        # Сначала миграция существующей «битой» базы, затем создание недостающих таблиц
        actions = migrate_db(conn)
        conn.execute(SCHEMA_STUDENTS)
        conn.execute(SCHEMA_USERS)
        conn.commit()
        _ensure_default_user(conn)
    return actions


def _hash_password(password: str, salt: bytes | None = None) -> str:
    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}$" + salt.hex() + "$" + digest.hex()


def _verify_password(password: str, stored: str) -> bool:
    try:
        parts = stored.split("$")
        if len(parts) == 4 and parts[0] == "pbkdf2_sha256":
            algorithm, iterations, salt_hex, digest_hex = parts
            salt = bytes.fromhex(salt_hex)
            candidate = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), salt,
                int(iterations)).hex()
            return hmac.compare_digest(candidate, digest_hex)
        # старый формат: "<salt_hex>$<digest_hex>" (100 000 итераций)
        salt_hex, digest_hex = parts[0], parts[1]
        if len(parts) != 2:
            return False
        salt = bytes.fromhex(salt_hex)
    except (ValueError, IndexError):
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                 salt, 100_000)
    return hmac.compare_digest(digest.hex(), digest_hex)


def change_password(username: str, old_password: str, new_password: str) -> bool:
    """Меняет пароль пользователя. True при успехе."""
    if not new_password or len(new_password) < 4:
        return False
    with connect_to_db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        if row is None or not _verify_password(old_password, row["password_hash"]):
            return False
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE username = ?",
            (_hash_password(new_password), username))
        conn.commit()
    return True


def _ensure_default_user(conn: sqlite3.Connection) -> None:
    """Создаёт учётную запись admin/admin, если таблица users пуста.

    При наличии legacy-таблицы с колонкой `password` (открытый текст) —
    конвертирует пароли в хеши.
    """
    from db_schema import table_columns

    user_cols = table_columns(conn, "users")
    if not user_cols:
        return

    if "password" in user_cols and "password_hash" not in user_cols:
        # Миграция легаси-схемы: открытый пароль -> хеш
        conn.execute("ALTER TABLE users RENAME COLUMN password TO password_hash")
        rows = conn.execute("SELECT id, password_hash FROM users").fetchall()
        for row in rows:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (_hash_password(row["password_hash"]), row["id"]),
            )
        conn.commit()

    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            ("admin", _hash_password("admin")),
        )
        conn.commit()


# ---------------------------------------------------------------------------
# Пользователи
# ---------------------------------------------------------------------------
def check_user(username: str, password: str) -> bool:
    """Проверяет логин/пароль. Возвращает True/False."""
    with connect_to_db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
    if row is None:
        return False
    return _verify_password(password, row["password_hash"])


def create_user(username: str, password: str) -> bool:
    """Создаёт пользователя. False, если имя занято."""
    try:
        with connect_to_db() as conn:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, _hash_password(password)),
            )
        return True
    except sqlite3.IntegrityError:
        return False


# ---------------------------------------------------------------------------
# Студенты
# ---------------------------------------------------------------------------
SORTABLE_COLUMNS = set(STUDENT_COLUMNS)  # любые канонические колонки (включая id)

# Колонки, доступные для сортировки в списке студентов (UI).
# Расширенное представление: помимо базовых колонок списка — дата рождения,
# гражданство, контакты и суммарный балл поступления.
LIST_SORTABLE_COLUMNS = [
    "id", "o_surname", "o_name", "o_lastname", "o_course", "o_group_name",
    "o_date_of_birth", "o_citizenship", "kontact_number", "kontact_email",
    "da_summary_score",
]


def _clean_student_data(data: dict) -> dict:
    """Оставляет только канонические колонки, пустые строки -> NULL."""
    cleaned: dict = {}
    for key, value in data.items():
        if key not in STUDENT_COLUMNS or key == "id":
            continue  # защита: неизвестные/служебные поля не попадают в SQL
        if isinstance(value, str):
            value = value.strip() or None
        if key in _INTEGER_FIELDS and value is not None:
            try:
                value = int(value)
            except (TypeError, ValueError):
                value = None
        cleaned[key] = value
    return cleaned


def validate_student_data(data: dict) -> list[str]:
    """Возвращает список ошибок валидации (пустой список = всё в порядке)."""
    errors: list[str] = []
    for field in _NOT_NULL_FIELDS:
        if not data.get(field):
            errors.append(
                f"Поле «{FIELD_LABELS.get(field, field)}» обязательно для заполнения.")
    age = data.get("o_age")
    if age is not None and str(age).strip():
        try:
            if not 1 <= int(age) <= 120:
                errors.append("Возраст должен быть от 1 до 120.")
        except ValueError:
            errors.append("Возраст должен быть числом.")
    course = data.get("o_course")
    if course is not None and str(course).strip():
        try:
            if not 1 <= int(course) <= 6:
                errors.append("Курс должен быть от 1 до 6.")
        except ValueError:
            errors.append("Курс должен быть числом.")
    email = data.get("kontact_email")
    if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        errors.append("Некорректный адрес электронной почты.")
    phone = data.get("kontact_number")
    if phone and not re.match(r"^\+?[\d\s()\-]{5,20}$", str(phone)):
        errors.append(
            "Номер телефона может содержать только цифры, пробелы, "
            "скобки, дефис и «+» (не более 20 символов).")
    return errors


def add_student(data: dict) -> int:
    """Вставляет студента, возвращает id новой записи.

    Бросает ValueError со списком ошибок, если не заполнены обязательные поля.
    """
    cleaned = _clean_student_data(data)
    errors = validate_student_data(cleaned)
    if errors:
        raise ValueError("; ".join(errors))
    columns = ", ".join(cleaned.keys())
    placeholders = ", ".join("?" for _ in cleaned)
    with connect_to_db() as conn:
        cur = conn.execute(
            f"INSERT INTO students ({columns}) VALUES ({placeholders})",
            tuple(cleaned.values()),
        )
        conn.commit()
        return cur.lastrowid


def update_student(student_id: int, data: dict) -> int:
    """Обновляет поля студента по id. Возвращает число изменённых строк.

    ValueError — если после применения обновлений обязательное поле оказалось
    пустым (иначе SQLite бросил бы IntegrityError прямо из UI).
    """
    cleaned = _clean_student_data(data)
    if not cleaned:
        return 0
    current = get_student(student_id)
    current_data = dict(current) if current is not None else {}
    merged = dict(current_data)
    merged.update(cleaned)

    # 1) обязательные поля: после применения обновления они не должны стать пустыми
    missing_required = [f for f in _NOT_NULL_FIELDS if not merged.get(f)]
    errors = [f"Поле «{FIELD_LABELS.get(f, f)}» обязательно для заполнения."
              for f in missing_required]

    # 2) прочие правила (телефон, почта, диапазоны) — только по полям, которые
    #    реально меняются в этом обновлении; старые невалидные данные в других
    #    колонках не должны блокировать редактирование.
    _ERROR_FIELD_PREFIXES = {
        "Некорректный адрес": "kontact_email",
        "Номер телефона": "kontact_number",
        "Возраст": "o_age",
        "Курс": "o_course",
    }
    for error in validate_student_data(merged):
        if error.endswith("обязательно для заполнения."):
            continue  # уже учтено выше
        field = next((f for p, f in _ERROR_FIELD_PREFIXES.items()
                      if error.startswith(p)), None)
        # блокируем только если поле реально ИЗМЕНИЛОСЬ в этом обновлении:
        # старое невалидное значение, переданное формой без правки, не должно
        # мешать сохранению других полей (оно и так лежит в БД).
        if (field is not None and cleaned.get(field) is not None
                and current is not None
                and str(current_data.get(field)) != str(cleaned[field])):
            errors.append(error)
    if errors:
        raise ValueError("; ".join(dict.fromkeys(errors)))
    assignments = ", ".join(f"{c} = ?" for c in cleaned)
    with connect_to_db() as conn:
        cur = conn.execute(
            f"UPDATE students SET {assignments} WHERE id = ?",
            (*cleaned.values(), student_id),
        )
        conn.commit()
        return cur.rowcount


def delete_student(student_id: int) -> int:
    with connect_to_db() as conn:
        cur = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        return cur.rowcount


def _collation_nocase(locale: str) -> bool:
    """Пытаемся включить ICU-коллаацию NOCASE (если доступна PyICU).

    Реализация перенесена в модуль sorting (опциональная зависимость);
    функция оставлена как обратная совместимость для старых тестов/кода.
    """
    return sorting.has_icu()


def _fold(expr: str) -> str:
    """SQL-выражение для регистро/ё-независимого сравнения текста.

    Встроенные LOWER/UPPER в SQLite работают только с латиницей, поэтому
    при недоступности ICU используется Python-функция lower_ru()
    (полный Unicode-lower + замена 'ё' на 'е').
    """
    if _USE_ICU:
        return f"{expr} COLLATE {sorting._COLLATION_NAME}"
    return f"REPLACE(lower_ru({expr}), 'ё', 'е')"


def _fold_param(expr: str) -> str:
    """Свёртка параметризованного значения (?) к тому же порядку, что и _fold.

    При доступном ICU выражение вида `?` получает COLLATE — тогда значение
    из Python сравнивается «по-человечески» без явной транслитерации.
    Без ICU — тот же lower_ru+ё->е.
    """
    if _USE_ICU:
        return f"{expr} COLLATE {sorting._COLLATION_NAME}"
    return f"REPLACE(lower_ru({expr}), 'ё', 'е')"


def _lower_ru(text):
    """Полное Unicode-приведение к нижнему регистру (включая кириллицу)."""
    return "" if text is None else str(text).lower().replace("Ё", "е").replace("ё", "е")


def _build_filters(filters: dict | None):
    """Точные (регистронезависимые) условия WHERE по каноническим колонкам.

    Используется фильтрами «Курс»/«Группа» в UI. Значения параметризуются,
    имена колонок берутся только из whitelist STUDENT_COLUMNS — инъекции
    исключены. Пустые значения игнорируются. Возвращает (sql, params).

    Дополнительно поддерживаются диапазонные фильтры (значения — кортеж
    (min, max), либо dict {"from": ..., "to": ...}):
      * keys вида "<колонка>_from" / "<колонка>_to" — нижняя/верхняя граница;
      * ключ "range:<колонка>" — обе границы сразу.
    TEXT-колонки предполагают ISO-формат дат (ГГГГ-ММ-ДД), где лексикографическое
    сравнение совпадает с хронологическим; INTEGER — числовое сравнение.
    Пустые/None границы пропускаются.
    """
    conds: list[str] = []
    params: list = []

    def add_range(column: str, lo, hi):
        if column not in SORTABLE_COLUMNS or column == "id":
            return
        for bound, op in ((lo, ">="), (hi, "<=")):
            if bound is None or str(bound).strip() == "":
                continue
            value = str(bound).strip()
            if column in _INTEGER_FIELDS:
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    continue  # нечисловое значение границы игнорируем
            # ''/NULL не должны «проходить» числовые/строковые границы:
            # условие применяется только к непустым значениям колонки.
            conds.append(
                f"({column} IS NOT NULL AND CAST({column} AS TEXT) != ''"
                f" AND {column} {op} ?)")
            params.append(value)

    filters = dict(filters or {})
    # явные диапазоны: range:<колонка> -> (min, max)
    for key in [k for k in filters if str(k).startswith("range:")]:
        spec = filters.pop(key)
        if isinstance(spec, dict):
            add_range(key[len("range:"):], spec.get("from"), spec.get("to"))
        elif isinstance(spec, (tuple, list)) and len(spec) == 2:
            add_range(key[len("range:"):], spec[0], spec[1])
    # компактный синтаксис: <колонка>_from / <колонка>_to
    for suffix, is_from in (("_from", True), ("_to", False)):
        for key in [k for k in filters if str(k).endswith(suffix)]:
            column = key[: -len(suffix)]
            bound = filters.pop(key)
            if column in SORTABLE_COLUMNS and column != "id":
                add_range(column, bound if is_from else None,
                          None if is_from else bound)
    # точные фильтры (то, что осталось)
    for key, value in filters.items():
        if key not in SORTABLE_COLUMNS or key == "id":
            continue
        if value is None or str(value).strip() == "":
            continue
        conds.append(f"{_fold(key)} = {_fold_param('?')}")
        params.append(str(value).strip())
    return " AND ".join(conds), tuple(params)


def _build_search_cond(search: str):
    """Регистронезависимое условие поиска по ФИО/группе.

    SQLite встроенный LIKE не меняет регистр кириллицы, поэтому сравнение
    идёт через свёртку регистра (_fold): ICU-collation (если доступна)
    либо LOWER+REPLACE('ё'->'е').
    """
    like = f"%{_lower_ru(search.strip())}%"
    concat = ("o_surname || ' ' || o_name || ' ' || COALESCE(o_lastname, '')"
              " || ' ' || COALESCE(o_group_name, '')")
    if _USE_ICU:
        # параметр тоже нужно свернуть к тому же collation-порядку
        return f"{_fold(concat)} LIKE ? COLLATE {sorting._COLLATION_NAME}", (like,)
    return f"{_fold(concat)} LIKE ?", (like,)


def _build_order_by(sort_by: str | None, sort_desc: bool) -> str:
    """SQL ORDER BY по канонической колонке (whitelist — инъекции исключены).

    * TEXT-колонки сортируются «по-человечески»: при доступном PyICU через
      COLLATE ru_human, иначе встроенной коллацией NOCASE (для латиницы)
      либо BINARY;
    * INTEGER-колонки — численно, NULL-ы всегда в конце (и при ASC, и DESC);
    *sortable id как финальный tie-breaker для стабильной пагинации.
    """
    if sort_by not in SORTABLE_COLUMNS:
        return "ORDER BY o_surname, o_name, id"
    direction = "DESC" if sort_desc else "ASC"
    # Пустые значения (NULL или '') всегда в конце таблицы независимо от
    # направления сортировки. Первый ключ — флаг «заполненности»
    # (1 = есть данные, 0 = пусто); сортируем его DESC, чтобы сначала шли
    # заполненные строки. Приём работает и для NULL, и для '', и не зависит
    # от поддержки NULLS FIRST/LAST конкретной сборкой SQLite.
    is_empty = f"(CASE WHEN {sort_by} IS NULL OR CAST({sort_by} AS TEXT)='' " \
               f"THEN 0 ELSE 1 END)"
    null_flag = "" if sort_by == "id" else f"{is_empty} DESC, "
    if sort_by == "id":
        # сортировка по номеру записи; NULL у id невозможен
        return f"ORDER BY id {direction}"
    if sort_by in _INTEGER_FIELDS:
        expr = f"{sort_by}"
    elif _USE_ICU:
        expr = f"{sort_by} COLLATE {sorting._COLLATION_NAME}"
    else:
        # «Человеческая» сортировка без ICU: сворачиваем регистр и букву ё
        # (lower_ru + замена 'ё'->'е'), как в поиске; NOCASE сам по себе
        # кириллицу не понимает.
        expr = f"REPLACE(lower_ru({sort_by}), 'ё', 'е')"
    return f"ORDER BY {null_flag}{expr} {direction}, id"


def _prepare_conn(conn: sqlite3.Connection) -> None:
    """Регистрирует на соединении вспомогательные функции/коллации."""
    sorting.register_collation(conn)
    # lower_ru нужна и без ICU (складка ORDER BY/LIKE), и с ICU
    # (точная фильтрация _build_filters сравнивает через _lower_ru(?)).
    conn.create_function("lower_ru", 1, _lower_ru)


def _build_where(search: str, filters: dict | None):
    """Общее WHERE для get_students/count_students (поиск + точные фильтры)."""
    conds: list[str] = []
    params: list = []
    if search and search.strip():
        cond, p = _build_search_cond(search)
        conds.append(cond)
        params.extend(p)
    filt_sql, filt_params = _build_filters(filters)
    if filt_sql:
        conds.append(filt_sql)
        params.extend(filt_params)
    return (" WHERE " + " AND ".join(conds)) if conds else "", tuple(params)


def get_students(search: str = "", limit: int | None = None,
                 offset: int = 0, sort_by: str | None = None,
                 sort_desc: bool = False,
                 filters: dict | None = None) -> list[sqlite3.Row]:
    """Список студентов; при search фильтрует по ФИО/группе (безопасно).

    limit=None — без ограничения выборки; иначе не более `limit` записей,
    начиная со смещения `offset` (для пагинации).
    sort_by/sort_desc — сортировка по канонической колонке (см. _build_order_by).
    filters — точные регистронезависимые фильтры {колонка: значение}
    (например {"o_course": "2", "o_group_name": "А-12"}).
    """
    with connect_to_db() as conn:
        _prepare_conn(conn)
        sql = "SELECT * FROM students"
        where, params = _build_where(search, filters)
        sql += where
        sql += " " + _build_order_by(sort_by, sort_desc)
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params = params + (int(limit), int(offset))
        return conn.execute(sql, params).fetchall()


def count_students(search: str = "", filters: dict | None = None) -> int:
    """Число студентов, удовлетворяющих поиску и точным фильтрам."""
    with connect_to_db() as conn:
        _prepare_conn(conn)
        where, params = _build_where(search, filters)
        return conn.execute(
            f"SELECT COUNT(*) FROM students{where}", params).fetchone()[0]


def distinct_values(column: str) -> list[str]:
    """Отсортированные непустые значения колонки (для выпадающих фильтров).

    Колонка проверяется по whitelist STUDENT_COLUMNS; возвращаются строки.
    """
    if column not in SORTABLE_COLUMNS or column == "id":
        raise ValueError(f"Неизвестная колонка: {column!r}")
    with connect_to_db() as conn:
        _prepare_conn(conn)
        order = _fold(column)
        rows = conn.execute(
            f"SELECT DISTINCT CAST({column} AS TEXT) AS v FROM students "
            f"WHERE {column} IS NOT NULL AND TRIM(CAST({column} AS TEXT)) != '' "
            f"ORDER BY {order}").fetchall()
    return [r["v"] for r in rows]


def get_student(student_id: int):
    with connect_to_db() as conn:
        return conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()


def get_student_count() -> int:
    """Общее число студентов (без фильтра)."""
    return count_students("")


# ---------------------------------------------------------------------------
# Экспорт
# ---------------------------------------------------------------------------
CSV_EXPORT_COLUMNS = [
    "id", "o_surname", "o_name", "o_lastname", "o_age", "o_course",
    "o_group_name", "o_date_of_birth", "o_citizenship",
    "kontact_residential_address", "kontact_number", "kontact_email",
    "ld_inn", "ld_snils", "ld_oms",
]


def _export_columns(columns):
    """Whitelist пользовательского набора колонок экспорта (безопасный порядок)."""
    if not columns:
        return None
    allowed = set(STUDENT_COLUMNS)
    seen, out = set(), []
    for c in columns:
        if c in allowed and c != "id" and c not in seen:
            seen.add(c)
            out.append(c)
    return out or None


def export_students_csv(path: str, search: str = "",
                        filters: dict | None = None,
                        columns=None) -> int:
    """Выгружает студентов (с учётом поиска/фильтров) в CSV; возвращает число строк."""
    import csv

    rows = get_students(search, filters=filters)
    cols = _export_columns(columns) or list(CSV_EXPORT_COLUMNS)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        # FIELD_LABELS определён ниже в этом модуле — обращение во время вызова
        writer.writerow([FIELD_LABELS.get(c, c.upper()) for c in cols])
        for row in rows:
            writer.writerow(["" if row[c] is None else row[c]
                             for c in cols])
    return len(rows)


def export_students_xlsx(path: str, search: str = "",
                         filters: dict | None = None,
                         columns=None) -> int:
    """Выгружает студентов (с учётом поиска/фильтров) в XLSX; возвращает число строк."""
    import export
    return export.export_students_xlsx(
        path, get_students(search, filters=filters), columns=columns)


def export_students_pdf(path: str, search: str = "",
                        title: str = "Список студентов",
                        filters: dict | None = None,
                        columns=None) -> int:
    """Выгружает студентов (с учётом поиска/фильтров) в PDF; возвращает число строк."""
    import export
    return export.export_students_pdf(
        path, get_students(search, filters=filters), title, columns=columns)


# ---------------------------------------------------------------------------
# Резервные копии БД
# ---------------------------------------------------------------------------
BACKUP_SUBDIR = "backups"


def backup_db(dest_dir: str | None = None) -> str:
    """Создаёт резервную копию файла БД через sqlite3 «Online Backup API».

    Копия консистентна даже при открытых транзакциях (в отличие от простого
    копирования файла). Файл сохраняется в <dest_dir>/kanzler_<UTC>.db
    (по умолчанию — подпапка backups рядом с БД). Возвращает путь к копии.
    """
    from datetime import datetime, timezone

    dest_dir = dest_dir or os.path.join(BASE_DIR, BACKUP_SUBDIR)
    os.makedirs(dest_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    # уникальное имя: при нескольких копиях в пределах одной секунды
    # добавляется счётник, чтобы не затирать предыдущий бэкап
    dest_path = os.path.join(dest_dir, f"kanzler_{stamp}.db")
    counter = 1
    while os.path.exists(dest_path):
        dest_path = os.path.join(dest_dir, f"kanzler_{stamp}_{counter}.db")
        counter += 1

    source = connect_to_db()
    try:
        target = sqlite3.connect(dest_path)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()
    return dest_path


AUTO_BACKUP_SUBDIR = os.path.join("backups", "auto")
AUTO_BACKUP_KEEP = 10   # сколько последних автокопий храним (ротация)


def auto_backup(keep: int = AUTO_BACKUP_KEEP,
                max_age_hours: float = 24.0,
                dest_dir: str | None = None) -> str | None:
    """Автоматическая резервная копия с ротацией (вызывается при старте).

    Копия создаётся не чаще одного раза в max_age_hours (сравнивается mtime
    самой свежей автокопии); всего хранится не более keep копий — старые
    удаляются. Возвращает путь к новой копии или None, если копия уже
    свежая (создавать нечего).
    """
    from datetime import datetime

    dest_dir = dest_dir or os.path.join(BASE_DIR, AUTO_BACKUP_SUBDIR)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    existing = [f for f in sorted(os.listdir(dest_dir))
                if f.startswith("auto_") and f.endswith(".db")] \
        if os.path.isdir(dest_dir) else []
    if existing:
        newest = os.path.getmtime(os.path.join(dest_dir, existing[-1]))
        age_hours = (datetime.now().timestamp() - newest) / 3600.0
        if age_hours < max_age_hours:
            return None                       # копия сегодня уже делалась

    path = backup_db(dest_dir)
    # переименовываем kanzler_<UTC>.db -> auto_<местное время>_<UTC>.db,
    # чтобы автокопии отличались от ручных и сортировались по имени;
    # если файл с таким именем уже есть (несколько копий за одну секунду) —
    # оставляем kanzler_-имя: ротация учитывает оба префикса
    base = os.path.basename(path)
    new_name = f"auto_{stamp}_{base[len('kanzler_'):]}"
    new_path = os.path.join(dest_dir, new_name)
    try:
        if not os.path.exists(new_path):
            os.replace(path, new_path)
        else:
            new_path = path
    except OSError:                           # pragma: no cover
        return path
    # ротация: оставляем только keep самых свежих (включая копии, не
    # переименованные из-за коллизии имён в пределах одной секунды)
    items = sorted(f for f in os.listdir(dest_dir)
                   if (f.startswith("auto_") or f.startswith("kanzler_"))
                   and f.endswith(".db"))
    for old in items[:-keep] if keep > 0 else []:
        try:
            os.remove(os.path.join(dest_dir, old))
        except OSError:                       # pragma: no cover
            pass
    return new_path


def list_backups(dest_dir: str | None = None) -> list[dict]:
    """Информация о существующих резервных копиях (по убыванию времени)."""
    dest_dir = dest_dir or os.path.join(BASE_DIR, BACKUP_SUBDIR)
    if not os.path.isdir(dest_dir):
        return []
    items = []
    for name in os.listdir(dest_dir):
        if name.startswith("kanzler_") and name.endswith(".db"):
            full = os.path.join(dest_dir, name)
            stat = os.stat(full)
            items.append({"name": name, "path": full,
                          "size": stat.st_size, "mtime": stat.st_mtime})
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


def _is_backup_db(path: str) -> bool:
    """Проверяет, что файл — читаемая SQLite-база с таблицей students.

    Защита от восстановления из повреждённого/чужого файла: сначала
    «пробное» открытие в read-only режиме (file:...?mode=ro), затем
    проверка схемы и SELECT.
    """
    if not path or not os.path.isfile(path):
        return False
    uri = f"file:{os.path.abspath(path)}?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
    except sqlite3.Error:
        return False
    try:
        tables = {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if "students" not in tables:
            return False
        conn.execute("SELECT COUNT(*) FROM students").fetchone()
        return True
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def restore_db(src_path: str) -> str:
    """Восстанавливает рабочую БД из резервной копии (Online Backup API).

    Перед перезаписью автоматически создаётся «страховочная» копия текущего
    состояния, так что восстановление обратимо. Возвращает путь к страховочной
    копии. Бросает ValueError, если src_path не является корректной копией.
    """
    if not _is_backup_db(src_path):
        raise ValueError("Файл не является корректной резервной копией "
                         "(нет читаемой таблицы students).")
    safety = backup_db()  # страховка перед перезаписью
    working = connect_to_db()
    try:
        source = sqlite3.connect(src_path)
        try:
            source.backup(working)   # атомарно заменяет содержимое рабочей БД
        finally:
            source.close()
        working.commit()
    finally:
        working.close()
    return safety


# ---------------------------------------------------------------------------
# Сохранённые представления списка студентов
# ---------------------------------------------------------------------------
SCHEMA_VIEWS = """
CREATE TABLE IF NOT EXISTS saved_views (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    search TEXT NOT NULL DEFAULT '',
    filters TEXT NOT NULL DEFAULT '{}',
    sort_by TEXT,
    sort_desc INTEGER NOT NULL DEFAULT 0,
    columns TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def _ensure_views_columns(conn):
    """Мягкая миграция: добавляет колонку columns к ранней схеме saved_views."""
    existing = {r["name"] for r in
                conn.execute("PRAGMA table_info(saved_views)").fetchall()}
    if "columns" not in existing:
        conn.execute("ALTER TABLE saved_views"
                     " ADD COLUMN columns TEXT NOT NULL DEFAULT '[]'")


def save_view(name: str, search: str = "", filters: dict | None = None,
              sort_by: str | None = None, sort_desc: bool = False,
              columns: list[str] | None = None) -> int:
    """Сохраняет текущие параметры списка под именем (перезаписывает старое).

    Значения фильтров нормализуются строками; неизвестные колонки и пустые
    значения отбрасываются (в представлении хранится только валидное).
    columns — список ПОДПИСЕЙ столбцов UI (например ["Фамилия", "Курс"]);
    пустой/None означает «стандартный набор».
    """
    from json import dumps

    name = (name or "").strip()
    if not name:
        raise ValueError("Название представления не может быть пустым.")
    clean_filters = {}
    for key, value in (filters or {}).items():
        if key in SORTABLE_COLUMNS and key != "id" \
                and value is not None and str(value).strip():
            clean_filters[key] = str(value).strip()
    if sort_by is not None and sort_by not in SORTABLE_COLUMNS:
        sort_by = None
    clean_columns = [str(c).strip() for c in (columns or [])
                     if str(c).strip()]
    with connect_to_db() as conn:
        conn.execute(SCHEMA_VIEWS)
        _ensure_views_columns(conn)
        cur = conn.execute(
            "INSERT INTO saved_views (name, search, filters, sort_by, sort_desc,"
            " columns)"
            " VALUES (?, ?, ?, ?, ?, ?)"
            " ON CONFLICT(name) DO UPDATE SET"
            "  search = excluded.search,"
            "  filters = excluded.filters,"
            "  sort_by = excluded.sort_by,"
            "  sort_desc = excluded.sort_desc,"
            "  columns = excluded.columns",
            (name, (search or "").strip(), dumps(clean_filters),
             sort_by, 1 if sort_desc else 0, dumps(clean_columns)))
        conn.commit()
        return cur.lastrowid


def list_views() -> list[dict]:
    """Все сохранённые представления по алфавиту."""
    from json import loads

    with connect_to_db() as conn:
        conn.execute(SCHEMA_VIEWS)
        _ensure_views_columns(conn)
        rows = conn.execute(
            "SELECT * FROM saved_views ORDER BY name COLLATE NOCASE").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["filters"] = loads(d.get("filters") or "{}")
        except ValueError:
            d["filters"] = {}
        try:
            cols = loads(d.get("columns") or "[]")
            d["columns"] = cols if isinstance(cols, list) else []
        except ValueError:
            d["columns"] = []
        d["sort_desc"] = bool(d.get("sort_desc"))
        out.append(d)
    return out


def delete_view(name: str) -> int:
    with connect_to_db() as conn:
        conn.execute(SCHEMA_VIEWS)
        _ensure_views_columns(conn)
        cur = conn.execute("DELETE FROM saved_views WHERE name = ?",
                           ((name or "").strip(),))
        conn.commit()
        return cur.rowcount


# ---------------------------------------------------------------------------
# Маппинг «метка поля в UI -> колонка БД» (единственный источник правды).
# Используется страницей добавления/редактирования студента.
# ---------------------------------------------------------------------------
STUDENT_FORM_SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    ("Основные сведения", [
        ("o_surname", "Фамилия"),
        ("o_name", "Имя"),
        ("o_lastname", "Отчество"),
        ("o_gender", "Пол"),
        ("o_age", "Возраст"),
        ("o_course", "Курс"),
        ("o_group_name", "Группа"),
        ("o_date_of_birth", "Дата рождения"),
        ("o_place_of_birth", "Место рождения"),
        ("o_citizenship", "Гражданство"),
        ("o_nationality", "Национальность"),
        ("o_religion", "Вероисповедание"),
        ("o_marital_status", "Семейное положение"),
        ("o_occupation_before_military_service", "Род занятий до военной службы"),
        ("o_bad_habits", "Вредные привычки"),
        ("o_health_status", "Состояние здоровья"),
        ("o_sports_categories", "Спортивные разряды"),
        ("o_interests", "Интересы"),
        ("o_skills", "Навыки"),
        ("o_sociometric_indicators", "Социометрические показатели"),
    ]),
    ("Контакты", [
        ("kontact_residential_address", "Адрес проживания"),
        ("kontact_number", "Номер телефона"),
        ("kontact_email", "Электронная почта"),
    ]),
    ("Документы: Паспорт", [
        ("ld_pasport_series", "Серия паспорта"),
        ("ld_pasport_number", "Номер паспорта"),
        ("ld_pasport_date_given", "Дата выдачи"),
        ("ld_pasport_unit_code_given", "Код подразделения"),
        ("ld_pasport_place_given", "Кем выдан"),
        ("ld_passport_children", "Дети (если есть)"),
    ]),
    ("Документы: Военный билет", [
        ("ld_vb_series", "Серия военного билета"),
        ("ld_vb_number", "Номер военного билета"),
        ("ld_vb_date_given", "Дата выдачи"),
        ("ld_vb_place_given", "Кем выдан"),
        ("ld_vb_vs_date_of_conscription", "Дата призыва"),
        ("ld_vb_vs_called_upon", "Кем призван"),
        ("ld_vb_post_post", "Воинская должность"),
        ("ld_vb_post_assigned", "Кем назначен"),
        ("ld_vb_post_date_assigned", "Дата назначения"),
        ("ld_vb_post_number_order", "Номер приказа о назначении"),
        ("ld_vb_rank_rank", "Воинское звание"),
        ("ld_vb_rank_assigned", "Кем присвоено"),
        ("ld_vb_rank_date_assigned", "Дата присвоения звания"),
        ("ld_vb_rank_number_order", "Номер приказа о звании"),
        ("ld_vb_fingerprinting_date", "Дата дактилоскопии"),
        ("ld_vb_fingerprinting_place", "Место дактилоскопии"),
        ("ld_vb_contract_number", "Номер контракта"),
        ("ld_vb_contract_term", "Срок контракта"),
        ("ld_vb_contract_date", "Дата контракта"),
        ("ld_vb_contract_number_order", "Номер приказа о контракте"),
        ("ld_vb_period_of_service", "Период службы"),
    ]),
    ("Документы: ИНН, СНИЛС, ОМС", [
        ("ld_inn", "ИНН"),
        ("ld_snils", "СНИЛС"),
        ("ld_oms", "Полис ОМС"),
    ]),
    ("Документы: Образование", [
        ("ld_education_tip", "Тип образования"),
        ("ld_education_level", "Уровень образования"),
        ("ld_education_series", "Серия документа"),
        ("ld_education_number", "Номер документа"),
        ("ld_education_date_given", "Дата выдачи"),
        ("ld_education_name_given", "Наименование учебного заведения"),
        ("ld_education_city", "Город"),
        ("ld_education_qualification", "Квалификация"),
        ("ld_education_specialization", "Специальность"),
        ("ld_education_form", "Форма обучения"),
    ]),
    ("Документы: Водительское удостоверение", [
        ("ld_drl_series", "Серия ВУ"),
        ("ld_drl_number", "Номер ВУ"),
        ("ld_drl_date_given", "Дата выдачи ВУ"),
        ("ld_drl_date_end", "Срок действия ВУ"),
        ("ld_drl_unit_code_given", "Код подразделения ВУ"),
        ("ld_drl_category", "Категория ВУ"),
    ]),
    ("Документы: Кредитная карта (CCV)", [
        ("ld_ccv_series", "Серия"),
        ("ld_ccv_number", "Номер"),
        ("ld_ccv_date_given", "Дата выдачи"),
    ]),
    ("Постоянная комиссия (ПВК)", [
        ("ld_pvk_date_counted", "Дата постановки на учёт"),
        ("ld_pvk_address", "Адрес"),
        ("ld_pvk_type_property", "Тип имущества"),
        ("ld_pvk_additional_number", "Дополнительный номер"),
        ("ld_pvk_messenger_main", "Основной мессенджер"),
        ("ld_pvk_messenger_additional", "Дополнительный мессенджер"),
    ]),
    ("Социальные сведения", [
        ("if_social_origin", "Социальное происхождение"),
        ("if_family_composition", "Состав семьи"),
        ("if_number_of_children", "Количество детей"),
        ("if_dysfunctional_relatives", "Неблагополучные родственники"),
    ]),
    ("Данные поступления", [
        ("da_score_chemistry", "Баллы: химия"),
        ("da_score_biology", "Баллы: биология"),
        ("da_score_rusian", "Баллы: русский язык"),
        ("da_score_fp", "Баллы: физкультура"),
        ("da_summary_score", "Суммарный балл"),
        ("da_group_number", "Номер группы"),
        ("da_score_diploma", "Баллы диплома"),
        ("da_additional_education", "Дополнительное образование"),
    ]),
    ("Родственники: Отец", [
        ("rd_father_surname", "Фамилия"),
        ("rd_father_name", "Имя"),
        ("rd_father_lastname", "Отчество"),
        ("rd_father_date_of_birth", "Дата рождения"),
        ("rd_father_place_of_birth", "Место рождения"),
        ("rd_father_citizenship", "Гражданство"),
        ("rd_father_passport_series", "Серия паспорта"),
        ("rd_father_passport_number", "Номер паспорта"),
        ("rd_father_passport_date_given", "Дата выдачи паспорта"),
        ("rd_father_passport_place_given", "Кем выдан паспорт"),
        ("rd_father_passport_unit_code_given", "Код подразделения"),
        ("rd_father_number", "Контактный номер"),
    ]),
    ("Родственники: Мать", [
        ("rd_mother_surname", "Фамилия"),
        ("rd_mother_name", "Имя"),
        ("rd_mother_lastname", "Отчество"),
        ("rd_mother_date_of_birth", "Дата рождения"),
        ("rd_mother_place_of_birth", "Место рождения"),
        ("rd_mother_citizenship", "Гражданство"),
        ("rd_mother_passport_series", "Серия паспорта"),
        ("rd_mother_passport_number", "Номер паспорта"),
        ("rd_mother_passport_date_given", "Дата выдачи паспорта"),
        ("rd_mother_passport_place_given", "Кем выдан паспорт"),
        ("rd_mother_passport_unit_code_given", "Код подразделения"),
        ("rd_mother_number", "Контактный номер"),
    ]),
    ("Прочее", [
        ("rd_other_info", "Дополнительная информация"),
    ]),
]

FIELD_LABELS: dict[str, str] = {
    column: label
    for _, fields in STUDENT_FORM_SECTIONS
    for column, label in fields
}

# Проверка целостности: каждая колонка (кроме id) покрыта формой
_covered = {c for _, fields in STUDENT_FORM_SECTIONS for c, _ in fields}
_missing = set(STUDENT_COLUMNS) - _covered - {"id"}
assert not _missing, f"Колонки без меток в форме: {_missing}"
