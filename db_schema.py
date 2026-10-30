"""Схема БД «Канцлер» и её миграция.

Модуль содержит:
  * STUDENT_COLUMNS — канонический список столбцов таблицы students
    (исправлены имена с пробелами и потерянные из-за пропущенных запятых столбцы);
  * SCHEMA_STUDENTS / SCHEMA_USERS — корректный DDL;
  * LEGACY_RENAMES + migrate_db() — безопасная миграция старой «битой» БД
    без потери данных (переименование колонок, добавление недостающих).
"""

import sqlite3

# ---------------------------------------------------------------------------
# Канонические столбцы таблицы students
# ---------------------------------------------------------------------------
STUDENT_COLUMNS = [
    "id",
    # Основные сведения (o_)
    "o_surname", "o_name", "o_lastname", "o_gender", "o_age",
    "o_course", "o_group_name", "o_date_of_birth", "o_place_of_birth",
    "o_citizenship", "o_nationality", "o_religion", "o_marital_status",
    "o_occupation_before_military_service",
    "o_bad_habits",              # раньше: битое имя "o_bad" (пробел в DDL)
    "o_health_status", "o_sports_categories", "o_interests", "o_skills",
    "o_sociometric_indicators",
    # Контакты (kontact_)
    "kontact_residential_address", "kontact_number", "kontact_email",
    # Документы: паспорт (ld_pasport_)
    "ld_pasport_series",         # раньше терялся из-за пропущенной запятой
    "ld_pasport_number", "ld_pasport_date_given",
    "ld_pasport_unit_code_given", "ld_pasport_place_given",
    "ld_passport_children",
    # Документы: военный билет (ld_vb_)
    "ld_vb_series", "ld_vb_number", "ld_vb_date_given", "ld_vb_place_given",
    "ld_vb_vs_date_of_conscription", "ld_vb_vs_called_upon",
    "ld_vb_post_post", "ld_vb_post_assigned", "ld_vb_post_date_assigned",
    "ld_vb_post_number_order",
    "ld_vb_rank_rank", "ld_vb_rank_assigned", "ld_vb_rank_date_assigned",
    "ld_vb_rank_number_order",
    "ld_vb_fingerprinting_date", "ld_vb_fingerprinting_place",
    "ld_vb_contract_number", "ld_vb_contract_term", "ld_vb_contract_date",
    "ld_vb_contract_number_order", "ld_vb_period_of_service",
    # Документы: ИНН / СНИЛС / ОМС / образование / права (ld_)
    "ld_inn", "ld_snils", "ld_oms",
    "ld_education_tip", "ld_education_level", "ld_education_series",
    "ld_education_number", "ld_education_date_given", "ld_education_name_given",
    "ld_education_city", "ld_education_qualification",
    "ld_education_specialization", "ld_education_form",
    "ld_drl_series", "ld_drl_number", "ld_drl_date_given", "ld_drl_date_end",
    "ld_drl_unit_code_given", "ld_drl_category",
    "ld_ccv_series", "ld_ccv_number", "ld_ccv_date_given",
    # Постоянная комиссия (ld_pvk_)
    "ld_pvk_date_counted", "ld_pvk_address", "ld_pvk_type_property",
    "ld_pvk_additional_number",  # раньше: битое имя "ld_pvk_additional"
    "ld_pvk_messenger_main", "ld_pvk_messenger_additional",
    # Социальные сведения (if_)
    "if_social_origin",
    "if_family_composition",     # раньше: битое имя "if_family"
    "if_number_of_children", "if_dysfunctional_relatives",
    # Данные поступления (da_)
    "da_score_chemistry", "da_score_biology", "da_score_rusian", "da_score_fp",
    "da_summary_score",
    "da_group_number",           # раньше терялись из-за пропущенных запятых
    "da_score_diploma", "da_additional_education",
    # Родственники (rd_)
    "rd_father_surname", "rd_father_name", "rd_father_lastname",
    "rd_father_date_of_birth", "rd_father_place_of_birth", "rd_father_citizenship",
    "rd_father_passport_series", "rd_father_passport_number",
    "rd_father_passport_date_given", "rd_father_passport_place_given",
    "rd_father_passport_unit_code_given", "rd_father_number",
    "rd_mother_surname", "rd_mother_name", "rd_mother_lastname",
    "rd_mother_date_of_birth", "rd_mother_place_of_birth", "rd_mother_citizenship",
    "rd_mother_passport_series", "rd_mother_passport_number",
    "rd_mother_passport_date_given", "rd_mother_passport_place_given",
    "rd_mother_passport_unit_code_given", "rd_mother_number",
    "rd_other_info",
]

# Старые «битые» имена колонок -> канонические
LEGACY_RENAMES = {
    "o_bad": "o_bad_habits",
    "if_family": "if_family_composition",
    "ld_pvk_additional": "ld_pvk_additional_number",
}

# Столбец id задаётся отдельно (PRIMARY KEY AUTOINCREMENT),
# остальные по умолчанию TEXT, кроме числовых.
INTEGER_FIELDS = INTEGER_COLUMNS = {
    "o_age", "o_course", "if_number_of_children",
    "ld_pasport_series", "ld_pasport_number", "ld_vb_number",
    "ld_vb_contract_number", "ld_education_number", "ld_drl_number",
    "ld_ccv_number", "da_score_chemistry", "da_score_biology",
    "da_score_rusian", "da_score_fp", "da_summary_score", "da_group_number",
    "da_score_diploma",
}


_NOT_NULL_COLUMNS = NOT_NULL_STUDENT_FIELDS = (
    "o_surname", "o_name", "o_lastname", "o_course", "o_group_name")


def _column_ddl(name: str) -> str:
    if name == "id":
        return "id INTEGER PRIMARY KEY AUTOINCREMENT"
    col_type = "INTEGER" if name in INTEGER_COLUMNS else "TEXT"
    not_null = " NOT NULL" if name in _NOT_NULL_COLUMNS else ""
    return f"{name} {col_type}{not_null}"


SCHEMA_STUDENTS = (
    "CREATE TABLE IF NOT EXISTS students (\n"
    + ",\n".join(f"    {_column_ddl(c)}" for c in STUDENT_COLUMNS)
    + "\n);"
)

SCHEMA_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
"""


def table_columns(conn: sqlite3.Connection, table: str) -> list[str]:
    """Список имён столбцов существующей таблицы (пустой, если таблицы нет)."""
    return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def migrate_db(conn: sqlite3.Connection) -> list[str]:
    """Приводит существующую таблицу students к канонической схеме.

    * переименовывает legacy-колонки (данные сохраняются);
    * добавляет отсутствующие колонки.
    Возвращает список выполненных действий (для логов/тестов).
    """
    actions: list[str] = []
    existing = table_columns(conn, "students")
    if not existing:
        return actions  # таблицы ещё нет — её создаст init_db

    # SQLite < 3.25 не поддерживает ALTER TABLE ... RENAME COLUMN
    conn.execute("PRAGMA legacy_alter_table = OFF")

    for old, new in LEGACY_RENAMES.items():
        if old in existing and new not in existing:
            conn.execute(
                f"ALTER TABLE students RENAME COLUMN {old} TO {new}")
            actions.append(f"renamed {old} -> {new}")
            existing.remove(old)
            existing.append(new)

    has_rows = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] > 0

    for column in STUDENT_COLUMNS:
        if column == "id":
            continue
        if column not in existing:
            ddl = _column_ddl(column)
            if has_rows and column in _NOT_NULL_COLUMNS:
                # SQLite запрещает добавлять NOT NULL без DEFAULT в непустую
                # таблицу; временный DEFAULT '' сохраняет старые строки,
                # обязательность поля обеспечивает валидация приложения.
                ddl += " DEFAULT ''"
            conn.execute(f"ALTER TABLE students ADD COLUMN {ddl}")
            actions.append(f"added column {column}")
            existing.append(column)

    if actions:
        conn.commit()
    return actions
