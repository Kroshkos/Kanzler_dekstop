import sqlite3

# Подключение к базе данных SQLite
def connect_to_db():
    conn = sqlite3.connect('kanzler.db')  # Файл базы данных
    return conn

# Функция для выполнения SQL-запросов
def execute_query(query, params=None, fetch=False):
    conn = connect_to_db()
    cursor = conn.cursor()
    cursor.execute(query, params or ())
    if fetch:
        result = cursor.fetchall()
    else:
        conn.commit()
        result = None
    cursor.close()
    conn.close()
    return result

# Инициализация базы данных (создание таблиц)
def init_db():
    # Создание таблицы students
    query_students = """
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        o_surname TEXT NOT NULL,
        o_name TEXT NOT NULL,
        o_lastname TEXT NOT NULL,
        o_gender TEXT,
        o_age INTEGER,
        o_course INTEGER NOT NULL,
        o_group_name TEXT NOT NULL,
        o_date_of_birth TEXT,
        o_place_of_birth TEXT, 
        o_citizenship TEXT,
        o_nationality TEXT,
        o_religion TEXT,
        o_marital_status TEXT,
        o_occupation_before_military_service TEXT,
        o_bad habits TEXT,
        o_health_status TEXT,
        o_sports_categories TEXT,
        o_interests TEXT,
        o_skills TEXT,
        o_sociometric_indicators TEXT,
        kontact_residential_address TEXT,
        kontact_number TEXT,
        kontact_email TEXT
        ld_pasport_series INTEGER,
        ld_pasport_number INTEGER,
        ld_pasport_date_given TEXT,
        ld_pasport_unit_code_given TEXT,
        ld_pasport_place_given TEXT,
        ld_passport_children TEXT,
        ld_vb_series TEXT,
        ld_vb_number INTEGER,
        ld_vb_date_given TEXT,
        ld_vb_place_given TEXT,
        ld_vb_vs_date_of_conscription TEXT,
        ld_vb_vs_called_upon TEXT,
        ld_vb_post_post TEXT,
        ld_vb_post_assigned TEXT,
        ld_vb_post_date_assigned TEXT,
        ld_vb_post_number_order TEXT,
        ld_vb_rank_rank TEXT,
        ld_vb_rank_assigned TEXT,
        ld_vb_rank_date_assigned TEXT,
        ld_vb_rank_number_order TEXT,
        ld_vb_fingerprinting_date TEXT,
        ld_vb_fingerprinting_place TEXT,
        ld_vb_contract_number INTEGER,
        ld_vb_contract_term TEXT,
        ld_vb_contract_date TEXT,
        ld_vb_contract_number_order TEXT,
        ld_vb_period_of_service TEXT,
        ld_inn TEXT,
        ld_snils TEXT,
        ld_oms TEXT,
        ld_education_tip TEXT,
        ld_education_level TEXT,
        ld_education_series TEXT,
        ld_education_number INTEGER,
        ld_education_date_given TEXT,
        ld_education_name_given TEXT,
        ld_education_city TEXT,
        ld_education_qualification TEXT,
        ld_education_specialization TEXT,
        ld_education_form TEXT,
        ld_drl_series TEXT,
        ld_drl_number INTEGER,
        ld_drl_date_given TEXT,
        ld_drl_date_end TEXT,
        ld_drl_unit_code_given TEXT,
        ld_drl_category TEXT,
        ld_ccv_series TEXT,
        ld_ccv_number INTEGER,
        ld_ccv_date_given TEXT,
        ld_pvk_date_counted TEXT,
        ld_pvk_address TEXT,
        ld_pvk_type_property TEXT,
        ld_pvk_additional number TEXT,
        ld_pvk_messenger_main TEXT,
        ld_pvk_messenger_additional TEXT,
        if_social_origin TEXT,
        if_family composition TEXT,
        if_number_of_children INTEGER,
        if_dysfunctional_relatives TEXT,
        da_score_chemistry INTEGER,
        da_score_biology INTEGER,
        da_score_rusian INTEGER,
        da_score_fp INTEGER,
        da_summary_score INTEGER
        da_group_number INTEGER
        da_score_diploma TEXT,
        da_additional_education TEXT,
        rd_father_surname TEXT,
        rd_father_name TEXT,
        rd_father_lastname TEXT,
        rd_father_date_of_birth TEXT,
        rd_father_place_of_birth TEXT,
        rd_father_citizenship TEXT,
        rd_father_passport_series TEXT,
        rd_father_passport_number TEXT,
        rd_father_passport_date_given TEXT,
        rd_father_passport_place_given TEXT,
        rd_father_passport_unit_code_given TEXT,
        rd_father_number TEXT,
        rd_mother_surname TEXT,
        rd_mother_name TEXT,
        rd_mother_lastname TEXT,
        rd_mother_date_of_birth TEXT,
        rd_mother_place_of_birth TEXT,
        rd_mother_citizenship TEXT,
        rd_mother_passport_series TEXT,
        rd_mother_passport_number TEXT,
        rd_mother_passport_date_given TEXT,
        rd_mother_passport_place_given TEXT,
        rd_mother_passport_unit_code_given TEXT,
        rd_mother_number TEXT,
        rd_other_info TEXT
    );
    """
    execute_query(query_students)

    # Создание таблицы users
    query_users = """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL
    );
    """
    execute_query(query_users)

    # Добавление тестового пользователя (если его нет)
    test_user_query = "SELECT * FROM users WHERE username = 'admin'"
    if not execute_query(test_user_query, fetch=True):
        execute_query("INSERT INTO users (username, password) VALUES (?, ?)", ("1", "1"))

# Добавление студента
def add_student(full_name, course, group_name):
    query = "INSERT INTO students (full_name, course, group_name) VALUES (?, ?, ?)"
    execute_query(query, (full_name, course, group_name))

# Получение списка студентов
def get_students():
    query = "SELECT * FROM students"
    return execute_query(query, fetch=True)

# Проверка пользователя
def check_user(username, password):
    query = "SELECT * FROM users WHERE username = ? AND password = ?"
    return execute_query(query, (username, password), fetch=True)