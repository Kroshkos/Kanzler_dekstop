import flet as ft
import sqlite3
from database import execute_query, init_db

def main(page: ft.Page):
    page.title = "Форма данных"
    page.scroll = "auto"

    # Инициализация базы данных
    init_db()

    def save_data(event):
        # Сбор данных из всех полей формы
        data = {
            "o_surname": surname_field.value,
            "o_name": name_field.value,
            "o_lastname": lastname_field.value,
            "o_gender": gender_field.value,
            "o_age": age_field.value,
            "o_course": course_field.value,
            "o_group_name": group_field.value,
            "o_date_of_birth": dob_field.value,
            "o_place_of_birth": pob_field.value,
            "o_citizenship": citizenship_field.value,
            "o_nationality": nationality_field.value,
            "o_religion": religion_field.value,
            "o_marital_status": marital_status_field.value,
            "kontact_residential_address": address_field.value,
            "kontact_number": phone_field.value,
            "kontact_email": email_field.value,
            "ld_pasport_series": passport_series_field.value,
            "ld_pasport_number": passport_number_field.value,
            "ld_pasport_date_given": passport_date_field.value,
            "ld_pasport_unit_code_given": passport_unit_code_field.value,
            "ld_pasport_place_given": passport_place_field.value,
            "ld_passport_children": passport_children_field.value,
            "ld_vb_series": vb_series_field.value,
            "ld_vb_number": vb_number_field.value,
            "ld_vb_date_given": vb_date_field.value,
            "ld_vb_place_given": vb_place_field.value
        }

        # Создание SQL-запроса для вставки данных
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?" for _ in data.values()])
        query = f"INSERT INTO students ({columns}) VALUES ({placeholders})"

        # Выполнение запроса
        execute_query(query, tuple(data.values()))
        page.snack_bar = ft.SnackBar(ft.Text("Данные сохранены!"))
        page.snack_bar.open = True
        page.update()

    def create_section(title, fields):
        return ft.ExpansionPanel(
            header=ft.Text(title, weight="bold"),
            content=ft.Column(fields, spacing=10)
        )

    # Поля ввода для каждой секции
    surname_field = ft.TextField(label="Фамилия")
    name_field = ft.TextField(label="Имя")
    lastname_field = ft.TextField(label="Отчество")
    gender_field = ft.TextField(label="Пол")
    age_field = ft.TextField(label="Возраст")
    course_field = ft.TextField(label="Курс")
    group_field = ft.TextField(label="Группа")
    dob_field = ft.TextField(label="Дата рождения")
    pob_field = ft.TextField(label="Место рождения")
    citizenship_field = ft.TextField(label="Гражданство")
    nationality_field = ft.TextField(label="Национальность")
    religion_field = ft.TextField(label="Вероисповедание")
    marital_status_field = ft.TextField(label="Семейное положение")
    address_field = ft.TextField(label="Место жительства")
    phone_field = ft.TextField(label="Номер телефона")
    email_field = ft.TextField(label="Электронная почта")

    passport_series_field = ft.TextField(label="Серия паспорта")
    passport_number_field = ft.TextField(label="Номер паспорта")
    passport_date_field = ft.TextField(label="Дата выдачи паспорта")
    passport_unit_code_field = ft.TextField(label="Код подразделения")
    passport_place_field = ft.TextField(label="Кем выдан паспорт")
    passport_children_field = ft.TextField(label="Дети (если есть)")

    vb_series_field = ft.TextField(label="Серия военного билета")
    vb_number_field = ft.TextField(label="Номер военного билета")
    vb_date_field = ft.TextField(label="Дата выдачи военного билета")
    vb_place_field = ft.TextField(label="Кем выдан военный билет")

    general_section = create_section("Общие данные", [
        surname_field, name_field, lastname_field, gender_field, age_field,
        course_field, group_field, dob_field, pob_field, citizenship_field,
        nationality_field, religion_field, marital_status_field, address_field,
        phone_field, email_field
    ])

    passport_section = create_section("Личные документы: Паспорт", [
        passport_series_field, passport_number_field, passport_date_field,
        passport_unit_code_field, passport_place_field, passport_children_field
    ])

    vb_section = create_section("Личные документы: Военный билет", [
        vb_series_field, vb_number_field, vb_date_field, vb_place_field
    ])

    page.add(
        ft.Column([
            ft.ExpansionPanelList([general_section, passport_section, vb_section]),
            ft.ElevatedButton("Сохранить", on_click=save_data)
        ])
    )

ft.app(target=main)
