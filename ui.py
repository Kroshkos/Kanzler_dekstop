"""UI-слой приложения «Канцлер» (Flet 1.x).

Архитектура:
  * App — точка входа, хранит состояние сессии и переключает страницы
    через page.clean()/page.add() (одна активная страница);
  * BasePage — общий предок страниц (навигация, уведомления SnackBar);
  * Страницы: LoginPage, MenuPage, KadriWorkPage, StudentFormPage
    (добавление/редактирование), StudentsListPage, StudiWorkPage, VprWorkPage.

Все имена полей формы соответствуют каноническим колонкам БД
(database.STUDENT_FORM_SECTIONS) — маппинг «метка -> колонка» больше
не строится из подписей TextField.
"""

import flet as ft

import database as db


# ---------------------------------------------------------------------------
# Базовая страница
# ---------------------------------------------------------------------------
class BasePage(ft.Column):
    def __init__(self, app: "App"):
        super().__init__(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            width=float("inf"),
        )
        self.app = app

    # Навигация -------------------------------------------------------------
    @property
    def flet_page(self):
        """Настоящий ft.Page.

        Не используем имя self.page: в Flet 1.x это read-only свойство
        Control, возвращающее Page из дерева родителелей (или RuntimeError,
        если контрол ещё не добавлен на страницу).
        """
        return self.app.page

    def go(self, builder):
        """Переход на страницу: builder() -> BasePage."""
        self.app.show(builder())

    def notify(self, message: str, error: bool = False):
        self.flet_page.show_dialog(
            ft.SnackBar(
                ft.Text(message, color="white"),
                bgcolor="#c62828" if error else "#2e7d32",
            )
        )


def _menu_button(text: str, on_click, icon=None, width: float = 320) -> ft.FilledButton:
    return ft.FilledButton(
        content=text,
        icon=icon,
        on_click=on_click,
        width=width,
    )


# ---------------------------------------------------------------------------
# Страница входа
# ---------------------------------------------------------------------------
class LoginPage(BasePage):
    def __init__(self, app: "App"):
        super().__init__(app)
        self.username = ft.TextField(
            label="Имя пользователя", width=300, autofocus=True)
        self.password = ft.TextField(
            label="Пароль", width=300, password=True, can_reveal_password=True,
            on_submit=self._login)
        self.error_text = ft.Text("", color="red", size=13)

        self.controls = [
            ft.Text("Канцлер", size=32, weight=ft.FontWeight.BOLD),
            ft.Text("Вход в систему", size=18),
            self.username,
            self.password,
            _menu_button("Войти", self._login, icon=ft.Icons.LOGIN),
            self.error_text,
        ]

    def _login(self, e=None):
        username = (self.username.value or "").strip()
        password = (self.password.value or "").strip()
        if not username or not password:
            self.error_text.value = "Заполните все поля"
            self.flet_page.update()
            return
        try:
            if db.check_user(username, password):
                self.app.logged_in = True
                self.go(lambda: MenuPage(self.app))
            else:
                self.error_text.value = "Неверное имя пользователя или пароль"
                self.flet_page.update()
        except Exception as ex:  # показываем текст ошибки вместо падения
            self.error_text.value = f"Ошибка: {ex}"
            self.flet_page.update()


# ---------------------------------------------------------------------------
# Главное меню
# ---------------------------------------------------------------------------
class MenuPage(BasePage):
    def __init__(self, app: "App"):
        super().__init__(app)
        self.count_text = ft.Text(size=14, color="grey")
        self._refresh_count()

        self.controls = [
            ft.Text("Главное меню", size=24, weight=ft.FontWeight.BOLD),
            self.count_text,
            ft.Container(ft.Divider(), width=320),
            _menu_button("Кадровая работа",
                         lambda e: self.go(lambda: KadriWorkPage(self.app)),
                         icon=ft.Icons.PEOPLE),
            _menu_button("Учебная работа",
                         lambda e: self.go(lambda: StudiWorkPage(self.app)),
                         icon=ft.Icons.SCHOOL),
            _menu_button("Военно-политическая работа",
                         lambda e: self.go(lambda: VprWorkPage(self.app)),
                         icon=ft.Icons.SHIELD),
            ft.Container(ft.Divider(), width=320),
            _menu_button("Выйти", lambda e: self._logout(),
                         icon=ft.Icons.LOGOUT, width=320),
        ]

    def _refresh_count(self):
        try:
            self.count_text.value = f"Всего курсантов в базе: {db.get_student_count()}"
        except Exception:
            self.count_text.value = ""

    def _logout(self, e=None):
        self.app.logged_in = False
        self.go(lambda: LoginPage(self.app))


# ---------------------------------------------------------------------------
# Кадровая работа
# ---------------------------------------------------------------------------
class KadriWorkPage(BasePage):
    def __init__(self, app: "App"):
        super().__init__(app)
        self.controls = [
            ft.Text("Кадровая работа", size=24, weight=ft.FontWeight.BOLD),
            _menu_button("Добавить студента",
                         lambda e: self.go(lambda: StudentFormPage(self.app)),
                         icon=ft.Icons.PERSON_ADD),
            _menu_button("Показать студентов",
                         lambda e: self.go(lambda: StudentsListPage(self.app)),
                         icon=ft.Icons.LIST_ALT),
            _menu_button("Назад", lambda e: self.go(lambda: MenuPage(self.app)),
                         icon=ft.Icons.ARROW_BACK),
        ]


# ---------------------------------------------------------------------------
# Форма добавления / редактирования студента
# ---------------------------------------------------------------------------
class StudentFormPage(BasePage):
    def __init__(self, app: "App", student_id: int | None = None):
        super().__init__(app)
        self.student_id = student_id

        existing = {}
        if student_id is not None:
            row = db.get_student(student_id)
            if row is not None:
                existing = dict(row)

        title = ("Редактирование студента" if student_id is not None
                 else "Добавить студента")
        self.error_text = ft.Text("", color="red", size=13)

        # column -> TextField
        self.fields: dict[str, ft.TextField] = {}
        panels: list[ft.ExpansionPanel] = []
        for index, (section_title, columns) in enumerate(db.STUDENT_FORM_SECTIONS):
            text_fields = []
            for column, label in columns:
                required = column in db._NOT_NULL_FIELDS
                tf = ft.TextField(
                    label=f"{label} *" if required else label,
                    value="" if existing.get(column) is None else str(existing[column]),
                    keyboard_type=(ft.KeyboardType.NUMBER
                                   if column in db._INTEGER_FIELDS
                                   else ft.KeyboardType.TEXT),
                    width=280,
                )
                self.fields[column] = tf
                text_fields.append(tf)
            panels.append(ft.ExpansionPanel(
                key=ft.ValueKey(f"panel_{index}"),
                header=ft.Text(section_title, weight=ft.FontWeight.BOLD),
                expanded=(index == 0),
                can_tap_header=True,
                content=ft.Column(text_fields, spacing=8, scroll=ft.ScrollMode.AUTO,
                                  height=320 if len(text_fields) > 5 else None),
            ))

        save_label = "Сохранить" if student_id is not None else "Добавить"
        self.controls = [
            ft.Text(title, size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Поля, отмеченные *, обязательны для заполнения.",
                    size=12, color="grey"),
            self.error_text,
            ft.ExpansionPanelList(controls=panels, expand_icon_color=ft.Colors.BLUE),
            ft.Row(
                [
                    _menu_button(save_label, self._save, icon=ft.Icons.SAVE, width=180),
                    _menu_button("Отмена", self._cancel,
                                 icon=ft.Icons.CANCEL, width=180),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
            ),
        ]

    def _collect_data(self) -> dict:
        return {column: field.value for column, field in self.fields.items()}

    def _save(self, e=None):
        data = self._collect_data()
        errors = db.validate_student_data(data)
        if errors:
            self.error_text.value = "\n".join(errors)
            self.flet_page.update()
            return
        try:
            if self.student_id is None:
                new_id = db.add_student(data)
                self.notify(f"Студент добавлен (id {new_id}).")
            else:
                db.update_student(self.student_id, data)
                self.notify("Изменения сохранены.")
            self.go(lambda: StudentsListPage(self.app))
        except Exception as ex:
            self.error_text.value = f"Ошибка сохранения: {ex}"
            self.flet_page.update()

    def _cancel(self, e=None):
        if self.student_id is not None:
            self.go(lambda: StudentsListPage(self.app))
        else:
            self.go(lambda: KadriWorkPage(self.app))


# ---------------------------------------------------------------------------
# Список студентов
# ---------------------------------------------------------------------------
class StudentsListPage(BasePage):
    PAGE_SIZE = 25

    def __init__(self, app: "App"):
        super().__init__(app)
        self.search_field = ft.TextField(
            label="Поиск по фамилии / имени / группе", width=340,
            on_submit=lambda e: self._reload())
        self.status_text = ft.Text("", size=13, color="grey")
        self.table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Фамилия")),
                ft.DataColumn(ft.Text("Имя")),
                ft.DataColumn(ft.Text("Отчество")),
                ft.DataColumn(ft.Text("Курс")),
                ft.DataColumn(ft.Text("Группа")),
                ft.DataColumn(ft.Text("Действия")),
            ],
            rows=[],
        )

        self.controls = [
            ft.Text("Список студентов", size=24, weight=ft.FontWeight.BOLD),
            ft.Row(
                [
                    self.search_field,
                    ft.FilledButton("Найти", icon=ft.Icons.SEARCH,
                                    on_click=lambda e: self._reload()),
                    ft.OutlinedButton("Сброс", on_click=lambda e: self._reset_search()),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Row(
                [ft.Text("⚠ Кнопки ✏/🗑 работают после обновления списка (перезахода на страницу).",
                         size=11, color="grey")],
                visible=False,
            ),
            self.status_text,
            ft.Column([self.table], scroll=ft.ScrollMode.AUTO, width=float("inf")),
            ft.Row(
                [
                    _menu_button("Обновить", lambda e: self._reload(),
                                 icon=ft.Icons.REFRESH, width=180),
                    _menu_button("Назад", lambda e: self.go(lambda: KadriWorkPage(self.app)),
                                 icon=ft.Icons.ARROW_BACK, width=180),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        ]
        self._reload(update=False)

    def _reset_search(self, e=None):
        self.search_field.value = ""
        self._reload()

    def _edit(self, student_id: int):
        def handler(e=None):
            self.go(lambda: StudentFormPage(self.app, student_id=student_id))
        return handler

    def _delete(self, student_id: int):
        def handler(e=None):
            try:
                db.delete_student(student_id)
                self.notify(f"Студент id {student_id} удалён.")
                self._reload()
            except Exception as ex:
                self.status_text.value = f"Ошибка удаления: {ex}"
                self.flet_page.update()
        return handler

    def _reload(self, e=None, update: bool = True):
        try:
            students = db.get_students(self.search_field.value or "")
        except Exception as ex:
            self.status_text.value = f"Ошибка загрузки: {ex}"
            students = []
        rows = []
        for s in students[: self.PAGE_SIZE]:
            rows.append(ft.DataRow(cells=[
                ft.DataCell(ft.Text(str(s["id"]))),
                ft.DataCell(ft.Text(s["o_surname"] or "")),
                ft.DataCell(ft.Text(s["o_name"] or "")),
                ft.DataCell(ft.Text(s["o_lastname"] or "")),
                ft.DataCell(ft.Text(str(s["o_course"] or ""))),
                ft.DataCell(ft.Text(s["o_group_name"] or "")),
                ft.DataCell(ft.Row([
                    ft.IconButton(icon=ft.Icons.EDIT, tooltip="Редактировать",
                                  on_click=self._edit(s["id"])),
                    ft.IconButton(icon=ft.Icons.DELETE, tooltip="Удалить",
                                  on_click=self._delete(s["id"])),
                ])),
            ]))
        self.table.rows = rows
        more = "" if len(students) <= self.PAGE_SIZE else \
            f" Показаны первые {self.PAGE_SIZE} из {len(students)}."
        self.status_text.value = f"Найдено записей: {len(students)}.{more}"
        if update:
            self.flet_page.update()


# ---------------------------------------------------------------------------
# Заглушки остальных разделов
# ---------------------------------------------------------------------------
class _PlaceholderPage(BasePage):
    def __init__(self, app: "App", title: str):
        super().__init__(app)
        self.controls = [
            ft.Text(title, size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Раздел находится в разработке.", color="grey"),
            _menu_button("Назад", lambda e: self.go(lambda: MenuPage(self.app)),
                         icon=ft.Icons.ARROW_BACK),
        ]


class StudiWorkPage(_PlaceholderPage):
    def __init__(self, app: "App"):
        super().__init__(app, "Учебная работа")


class VprWorkPage(_PlaceholderPage):
    def __init__(self, app: "App"):
        super().__init__(app, "Военно-политическая работа")


# ---------------------------------------------------------------------------
# Приложение
# ---------------------------------------------------------------------------
class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.logged_in = False

        page.title = "Канцлер"
        page.padding = 24
        page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        page.vertical_alignment = ft.MainAxisAlignment.START
        page.theme_mode = ft.ThemeMode.LIGHT

    def show(self, view: BasePage):
        self.page.clean()
        self.page.add(view)

    def main(self):
        actions = db.init_db()
        if actions:
            print("Миграция БД:", "; ".join(actions))
        self.show(LoginPage(self))


def run():
    app_holder: dict = {}

    def main(page: ft.Page):
        app_holder["app"] = App(page)
        app_holder["app"].main()

    ft.run(main)
