import flet as ft
from pages.login_page import login_page
from pages.table_page import table_page

def main(page: ft.Page):
    # Установить выравнивание страницы
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.title = "Kancler"

    def navigate_to_table():
        page.clean()
        table_page(page)

    # Запуск страницы входа
    login_page(page, navigate_to_table)

ft.app(target=main)

