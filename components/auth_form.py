import flet as ft

def create_auth_form(on_submit):
    username_field = ft.TextField(label="Логин", width=300)
    password_field = ft.TextField(label="Пароль", width=300, password=True)

    login_button = ft.ElevatedButton(
        text="Войти",
        on_click=lambda e: on_submit(username_field.value, password_field.value)
    )

    # Создаем колонку с полями для ввода и кнопкой, центрируя их
    form = ft.Column(
        [
            username_field,
            password_field,
            login_button
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER
    )

    return form

