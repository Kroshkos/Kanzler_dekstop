import flet as ft
from components.auth_form import create_auth_form
from services.auth_service import AuthService

def login_page(page: ft.Page, navigate_to_table):
    auth_service = AuthService()

    def on_submit(username, password):
        if auth_service.authenticate(username, password):
            navigate_to_table()
        else:
            page.dialog = ft.AlertDialog(title=ft.Text("Ошибка"), content=ft.Text("Неверные логин или пароль"))
            page.dialog.show()

    auth_form = create_auth_form(on_submit)
    
    # Центрирование формы входа
    page.add(
        ft.Container(
            content=ft.Column(
                [auth_form],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            alignment=ft.alignment.center,
            width=400,
            height=300
        )
    )
