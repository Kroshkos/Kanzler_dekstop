import flet as ft
from database import add_student, get_students, check_user, execute_query

# Страница входа
class LoginPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.username = ft.TextField(label="Имя пользователя", width=300)
        self.password = ft.TextField(label="Пароль", width=300, password=True)
        self.login_button = ft.ElevatedButton("Войти", on_click=self.login_click)
        self.error_text = ft.Text(color="red")

        if self.page is None:
            raise ValueError("Page is null")
        if self.username is None:
            raise ValueError("Username is null")
        if self.password is None:
            raise ValueError("Password is null")
        if self.login_button is None:
            raise ValueError("Login button is null")
        if self.error_text is None:
            raise ValueError("Error text is null")

        self.controls = [
            ft.Text("Вход в систему", size=20, weight="bold"),
            self.username,
            self.password,
            self.login_button,
            self.error_text
        ]

    # Обработчик нажатия кнопки "Войти"
    def login_click(self, e):
        try:
            username = self.username.value.strip() if self.username and self.username.value else None
            password = self.password.value.strip() if self.password and self.password.value else None

            if not username or not password:
                self.error_text.value = "Заполните все поля"
            else:
                user = check_user(username, password)
                if user:
                    self.page.controls.clear()
                    self.page.add(KantslerApp(self.page))
                else:
                    self.error_text.value = "Неверное имя пользователя или пароль"

            self.page.update()
        except Exception as ex:
            self.error_text.value = f"Произошла ошибка: {ex}"
            self.page.update()

# Основная страница приложения
class KantslerApp(ft.Column):
    def __init__(self, page):
        super().__init__()
        if page is None:
            raise ValueError("Page is null")
        self.page = page
        self.kadri_button = ft.ElevatedButton("Кадровая работа", width=300, on_click=self.kadri_work_click)
        self.studi_button = ft.ElevatedButton("Учебная работа", width=300, on_click=self.studi_work_click)
        self.vpr_button = ft.ElevatedButton("Военно-политическая работа", width=300, on_click=self.vpr_click)

        if self.kadri_button is None:
            raise ValueError("Kadri button is null")
        if self.studi_button is None:
            raise ValueError("Studi button is null")
        if self.vpr_button is None:
            raise ValueError("Vpr button is null")

        self.controls = [
            ft.Text("Главное меню", size=20, weight="bold"),
            self.kadri_button,
            self.studi_button,
            self.vpr_button,
            ft.Divider()
        ]


    # Обработчик нажатия кнопки "Кадровая работа"
    def kadri_work_click(self, e):
        if self.page:
            self.page.controls.clear()
            self.page.add(KadriWorkPage(self.page))
            self.page.update()

    # Обработчик нажатия кнопки "Учебная работа"
    def studi_work_click(self, e):
        self.page.controls.clear()
        self.page.add(StudiWorkPage(self.page))
        self.page.update()

    # Обработчик нажатия кнопки "Военно-политическая работа"
    def vpr_click(self, e):
        self.page.controls.clear()
        self.page.add(VprWorkPage(self.page))
        self.page.update()

# Страница "Кадровая работа"
class KadriWorkPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        if page is None:
            raise ValueError("Page is null")
        self.page = page
        self.add_student_button = ft.ElevatedButton("Добавить студента", width=300, on_click=self.add_student_click)
        self.show_students_button = ft.ElevatedButton("Показать студентов", width=300, on_click=self.show_students_click)
        self.back_button = ft.ElevatedButton("Назад", on_click=self.back_click)

        if self.add_student_button is None:
            raise ValueError("Add student button is null")
        if self.show_students_button is None:
            raise ValueError("Show students button is null")
        if self.back_button is None:
            raise ValueError("Back button is null")

        self.controls = [
            ft.Text("Кадровая работа", size=20, weight="bold"),
            self.add_student_button,
            self.show_students_button,
            self.back_button
        ]

    # Обработчик нажатия кнопки "Добавить студента"
    def add_student_click(self, e):
        self.page.controls.clear()
        self.page.add(AddStudentPage(self.page))
        self.page.update()

    # Обработчик нажатия кнопки "Показать студентов"
    def show_students_click(self, e):
        self.page.controls.clear()
        self.page.add(ShowStudentsPage(self.page))
        self.page.update()

    # Обработчик нажатия кнопки "Назад"
    def back_click(self, e):
        self.page.controls.clear()
        self.page.add(KantslerApp(self.page))
        self.page.update()

class AddStudentPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page

        # Секции для ввода данных
        self.general_section = self.create_section("Общие данные", [
            ft.TextField(label="Фамилия"),
            ft.TextField(label="Имя"),
            ft.TextField(label="Отчество"),
            ft.TextField(label="Пол"),
            ft.TextField(label="Возраст"),
            ft.TextField(label="Курс"),
            ft.TextField(label="Группа"),
            ft.TextField(label="Дата рождения"),
            ft.TextField(label="Место рождения"),
            ft.TextField(label="Гражданство"),
            ft.TextField(label="Национальность"),
            ft.TextField(label="Вероисповедание"),
            ft.TextField(label="Семейное положение"),
            ft.TextField(label="Место жительства"),
            ft.TextField(label="Номер телефона"),
            ft.TextField(label="Электронная почта")
        ])

        self.passport_section = self.create_section("Личные документы: Паспорт", [
            ft.TextField(label="Серия паспорта"),
            ft.TextField(label="Номер паспорта"),
            ft.TextField(label="Дата выдачи паспорта"),
            ft.TextField(label="Код подразделения"),
            ft.TextField(label="Кем выдан паспорт"),
            ft.TextField(label="Дети (если есть)")
        ])

        self.vb_section = self.create_section("Личные документы: Военный билет", [
            ft.TextField(label="Серия военного билета"),
            ft.TextField(label="Номер военного билета"),
            ft.TextField(label="Дата выдачи военного билета"),
            ft.TextField(label="Кем выдан военный билет")
        ])

        # Кнопки
        self.add_button = ft.ElevatedButton("Добавить", on_click=self.add_student_click)
        self.back_button = ft.ElevatedButton("Назад", on_click=self.back_click)

        self.controls = [
            ft.Text("Добавить студента", size=20, weight="bold"),
            self.general_section,
            self.passport_section,
            self.vb_section,
            ft.Divider(),
            self.add_button,
            self.back_button
        ]

    def create_section(self, title, fields):
        return ft.ExpansionPanel(
            header=ft.Text(title, weight="bold"),
            content=ft.Column(fields, spacing=10)
        )

    # Обработчик нажатия кнопки "Добавить"
    def add_student_click(self, e):
        # Сбор данных из секций
        general_data = {field.label: field.value for field in self.general_section.content.controls}
        passport_data = {field.label: field.value for field in self.passport_section.content.controls}
        vb_data = {field.label: field.value for field in self.vb_section.content.controls}

        # Объединение данных в один словарь
        data = {**general_data, **passport_data, **vb_data}
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?" for _ in data.values()])
        query = f"INSERT INTO students ({columns}) VALUES ({placeholders})"

        execute_query(query, tuple(data.values()))

        self.page.snack_bar = ft.SnackBar(ft.Text("Студент добавлен!"))
        self.page.snack_bar.open = True
        self.page.update()

    # Обработчик нажатия кнопки "Назад"
    def back_click(self, e):
        self.page.controls.clear()
        self.page.add(KadriWorkPage(self.page))
        self.page.update()

# Страница "Показать студентов"
class ShowStudentsPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.back_button = ft.ElevatedButton("Назад", on_click=self.back_click)

        self.controls = [
            ft.Text("Список студентов", size=20, weight="bold"),
            ft.DataGrid(
                columns=[
                    ft.DataColumn(label="ID"),
                    ft.DataColumn(label="Имя"),
                    ft.DataColumn(label="Фамилия"),
                    ft.DataColumn(label="Отчество"),
                    ft.DataColumn(label="Курс набора"),
                    ft.DataColumn(label="Группа")
                ],
                rows=[
                    ft.DataRow(cells=[ft.DataCell(str(student.id)), ft.DataCell(student.name), ft.DataCell(student.surname), ft.DataCell(student.lastname), ft.DataCell(str(student.course)), ft.DataCell(student.group_name)]) for student in get_students()
                ]
            ),
            self.back_button
        ]

    # Обработчик нажатия кнопки "Назад"
    def back_click(self, e):
        self.page.controls.clear()        
        self.page.add(KadriWorkPage(self.page))
        self.page.update()


# Страница "Учебная работа"
class StudiWorkPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page            
        self.back_button = ft.ElevatedButton("Назад", on_click=self.back_click)

        self.controls = [
            ft.Text("Учебная работа", size=20, weight="bold"),
            self.back_button    
        ]

    # Обработчик нажатия кнопки "Назад" 
    def back_click(self, e):
        self.page.controls.clear()
        self.page.add(KantslerApp(self.page))
        self.page.update()

# Страница "Военно-политическая работа"
class VprWorkPage(ft.Column):
    def __init__(self, page):
        super().__init__()
        self.page = page            
        self.back_button = ft.ElevatedButton("Назад", on_click=self.back_click)

        self.controls = [
            ft.Text("Военно-политическая работа", size=20, weight="bold"),
            self.back_button
        ]

    # Обработчик нажатия кнопки "Назад"
    def back_click(self, e):
        self.page.controls.clear()
        self.page.add(KantslerApp(self.page))
        self.page.update()

