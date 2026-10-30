"""Слой доступа к базе данных приложения «Канцлер».

Все запросы параметризованы; имена колонок берутся только из
канонического списка db_schema.STUDENT_COLUMNS (SQL-инъекции через
названия полей исключены). Пароли пользователей хранятся в виде
PBKDF2-хешей.
"""

import hashlib
import os
import re
import sqlite3

from db_schema import (
    SCHEMA_STUDENTS,
    SCHEMA_USERS,
    STUDENT_COLUMNS,
    migrate_db,
)

# ---------------------------------------------------------------------------
# Путь к БД: по умолчанию рядом с этим файлом (не зависит от cwd),
# можно переопределить переменной окружения KANZLER_DB.
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("KANZLER_DB", os.path.join(BASE_DIR, "kanzler.db"))

_IDENTIFIER_RE = re.compile(r"^[a-z][a-z0-9_]*$")
assert all(_IDENTIFIER_RE.match(c) for c in STUDENT_COLUMNS)

_NOT_NULL_FIELDS = ("o_surname", "o_name", "o_lastname", "o_course", "o_group_name")

_INTEGER_FIELDS = {
    "o_age", "o_course", "if_number_of_children",
    "da_score_chemistry", "da_score_biology", "da_score_rusian",
    "da_score_fp", "da_summary_score", "da_group_number",
}


def connect_to_db() -> sqlite3.Connection:
    """Возвращает соединение с row_factory=sqlite3.Row."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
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
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex() + "$" + digest.hex()


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    candidate = _hash_password(password, salt)
    return candidate.split("$", 1)[1] == digest_hex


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
    """Обновляет поля студента по id. Возвращает число изменённых строк."""
    cleaned = _clean_student_data(data)
    if not cleaned:
        return 0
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


def get_students(search: str = "") -> list[sqlite3.Row]:
    """Список студентов; при search фильтрует по ФИО/группе (безопасно)."""
    with connect_to_db() as conn:
        if search:
            like = f"%{search.strip()}%"
            return conn.execute(
                """SELECT * FROM students
                   WHERE o_surname LIKE ? OR o_name LIKE ? OR o_group_name LIKE ?
                   ORDER BY o_surname, o_name""",
                (like, like, like),
            ).fetchall()
        return conn.execute(
            "SELECT * FROM students ORDER BY o_surname, o_name"
        ).fetchall()


def get_student(student_id: int):
    with connect_to_db() as conn:
        return conn.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        ).fetchone()


def get_student_count() -> int:
    with connect_to_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]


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
