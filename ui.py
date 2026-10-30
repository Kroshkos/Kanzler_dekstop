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

import os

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
                self.app.username = username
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
            _menu_button("Сменить пароль",
                         lambda e: self.go(lambda: ChangePasswordPage(self.app)),
                         icon=ft.Icons.KEY),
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
        self.app.username = None
        self.go(lambda: LoginPage(self.app))


# ---------------------------------------------------------------------------
# Смена пароля
# ---------------------------------------------------------------------------
class ChangePasswordPage(BasePage):
    def __init__(self, app: "App"):
        super().__init__(app)
        self.old_password = ft.TextField(label="Текущий пароль", width=300,
                                         password=True, can_reveal_password=True)
        self.new_password = ft.TextField(label="Новый пароль (мин. 4 символа)",
                                         width=300, password=True,
                                         can_reveal_password=True)
        self.repeat_password = ft.TextField(label="Повторите новый пароль",
                                            width=300, password=True,
                                            can_reveal_password=True)
        self.error_text = ft.Text("", color="red", size=13)

        self.controls = [
            ft.Text("Смена пароля", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(f"Пользователь: {app.username or ''}", size=13, color="grey"),
            self.old_password,
            self.new_password,
            self.repeat_password,
            self.error_text,
            ft.Row(
                [
                    _menu_button("Сохранить", self._submit, icon=ft.Icons.SAVE,
                                 width=180),
                    _menu_button("Назад", lambda e: self.go(lambda: MenuPage(self.app)),
                                 icon=ft.Icons.ARROW_BACK, width=180),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
            ),
        ]

    def _submit(self, e=None):
        errors = []
        old = self.old_password.value or ""
        new = self.new_password.value or ""
        repeat = self.repeat_password.value or ""
        if not old:
            errors.append("Введите текущий пароль.")
        if len(new) < 4:
            errors.append("Новый пароль должен быть не короче 4 символов.")
        if new != repeat:
            errors.append("Пароли не совпадают.")
        if errors:
            self.error_text.value = "\n".join(errors)
            self.flet_page.update()
            return
        if db.change_password(self.app.username, old, new):
            self.notify("Пароль изменён.")
            self.go(lambda: MenuPage(self.app))
        else:
            self.error_text.value = "Текущий пароль указан неверно."
            self.flet_page.update()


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

    # Колонки таблицы UI -> колонки БД (расширенное представление:
    # сортировка доступна по всем каноническим колонкам, в т.ч. дате
    # рождения, гражданству, контактам и суммарному баллу).
    _COLUMN_KEYS = {
        "ID": "id",
        "Фамилия": "o_surname",
        "Имя": "o_name",
        "Отчество": "o_lastname",
        "Курс": "o_course",
        "Группа": "o_group_name",
        "Дата рождения": "o_date_of_birth",
        "Гражданство": "o_citizenship",
        "Телефон": "kontact_number",
        "E-mail": "kontact_email",
        "Суммарный балл": "da_summary_score",
    }

    def __init__(self, app: "App"):
        super().__init__(app)
        self.page_index = 0
        self.sort_by: str | None = None   # None — порядок по умолчанию (ФИО)
        self.sort_desc = False
        # Набор/порядок подписей столбцов из сохранённого представления
        # (None — стандартный _COLUMN_KEYS). Задаётся применением view.
        self.view_columns: list[str] | None = None
        self.search_field = ft.TextField(
            label="Поиск по фамилии / имени / группе", width=340,
            on_submit=lambda e: self._search())
        # Точные фильтры по курсу и группе (значения — из самой БД)
        self.course_filter = ft.Dropdown(
            label="Курс", width=140, value="",
            options=self._filter_options("o_course"),
            on_select=lambda e: self._apply_filter())
        self.group_filter = ft.Dropdown(
            label="Группа", width=170, value="",
            options=self._filter_options("o_group_name"),
            on_select=lambda e: self._apply_filter())
        # Диапазонные фильтры: даты в ISO-формате (ГГГГ-ММ-ДД), числа — int.
        # Пустая граница игнорируется; записи без значения колонки
        # диапазоном отсекаются.
        self.dob_from = ft.TextField(label="Дата рождения с", width=150,
                                     hint_text="2000-01-01")
        self.dob_to = ft.TextField(label="по", width=150)
        self.score_from = ft.TextField(label="Суммарный балл от", width=160,
                                       keyboard_type=ft.KeyboardType.NUMBER)
        self.score_to = ft.TextField(label="до", width=120,
                                     keyboard_type=ft.KeyboardType.NUMBER)
        self.view_select = ft.Dropdown(
            label="Сохранённые представления", width=230, value="",
            options=self._view_options())
        self.status_text = ft.Text("", size=13, color="grey")
        self.prev_button = ft.OutlinedButton("← Назад", on_click=self._prev_page)
        self.next_button = ft.OutlinedButton("Вперёд →", on_click=self._next_page)
        self.page_info = ft.Text("", size=13)
        self.table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text(title),
                              on_sort=(self._make_sorter(key)
                                       if key else None))
                for title, key in self._COLUMN_KEYS.items()
            ] + [ft.DataColumn(ft.Text("Действия"))],
            rows=[],
            sort_ascending=True,
        )

        self.controls = [
            ft.Text("Список студентов", size=24, weight=ft.FontWeight.BOLD),
            ft.Row(
                [
                    self.view_select,
                    ft.OutlinedButton("Применить", icon=ft.Icons.FILTER_ALT,
                                      on_click=lambda e: self._apply_view()),
                    ft.OutlinedButton("Сохранить как…", icon=ft.Icons.BOOKMARK_ADD,
                                      on_click=lambda e: self._save_current_view()),
                    ft.OutlinedButton("Удалить представление",
                                      on_click=lambda e: self._delete_view()),
                    ft.OutlinedButton("Столбцы…", icon=ft.Icons.VIEW_COLUMN,
                                      on_click=lambda e: self._choose_columns()),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Row(
                [
                    self.search_field,
                    self.course_filter,
                    self.group_filter,
                    ft.FilledButton("Найти", icon=ft.Icons.SEARCH,
                                    on_click=lambda e: self._search()),
                    ft.OutlinedButton("Сброс", on_click=lambda e: self._reset_search()),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Row(
                [
                    self.dob_from, self.dob_to,
                    self.score_from, self.score_to,
                    ft.OutlinedButton("Применить диапазоны",
                                      icon=ft.Icons.TUNE,
                                      on_click=lambda e: self._apply_filter()),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            self.status_text,
            ft.Column([self.table], scroll=ft.ScrollMode.AUTO, width=float("inf")),
            ft.Row(
                [self.prev_button, self.page_info, self.next_button],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=16,
            ),
            ft.Row(
                [
                    _menu_button("Обновить", lambda e: self._reload(),
                                 icon=ft.Icons.REFRESH, width=170),
                    _menu_button("Экспорт CSV", lambda e: self._export("csv"),
                                 icon=ft.Icons.DOWNLOAD, width=170),
                    _menu_button("Экспорт XLSX", lambda e: self._export("xlsx"),
                                 icon=ft.Icons.SAVE_ALT, width=170),
                    _menu_button("Экспорт PDF", lambda e: self._export("pdf"),
                                 icon=ft.Icons.PICTURE_AS_PDF, width=170),
                    _menu_button("Печать отчёта", self._print_report,
                                 icon=ft.Icons.PRINT, width=170),
                    _menu_button("Импорт…", self._import_data,
                                 icon=ft.Icons.UPLOAD, width=170),
                    _menu_button("Резервная копия", self._backup_db,
                                 icon=ft.Icons.SAVE, width=170),
                    _menu_button("Восстановить из копии", self._restore_db,
                                 icon=ft.Icons.FOLDER_OPEN, width=170),
                    _menu_button("Назад", lambda e: self.go(lambda: KadriWorkPage(self.app)),
                                 icon=ft.Icons.ARROW_BACK, width=170),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        ]
        self._reload(update=False)

    # Фильтры ------------------------------------------------------------------
    @staticmethod
    def _filter_options(column: str) -> list[ft.dropdown.Option]:
        """Варианты выпадающего фильтра: «Все» + непустые значения колонки."""
        options = [ft.dropdown.Option(key="", text="Все")]
        try:
            for v in db.distinct_values(column):
                options.append(ft.dropdown.Option(key=v, text=v))
        except Exception:
            pass
        return options

    @staticmethod
    def _view_options() -> list[ft.dropdown.Option]:
        """Выпадающий список сохранённых представлений («— не выбрано —» + …)."""
        options = [ft.dropdown.Option(key="", text="— не выбрано —")]
        try:
            for v in db.list_views():
                options.append(ft.dropdown.Option(key=v["name"], text=v["name"]))
        except Exception:
            pass
        return options

    def _refresh_view_options(self):
        self.view_select.options = self._view_options()
        self.view_select.value = ""

    def _current_filters(self) -> dict:
        """Активные фильтры {колонка: значение} (пустые не включаются).

        Точные — курс/группа; диапазонные — «<колонка>_from»/«<колонка>_to»
        для даты рождения и суммарного балла. Порядок ключей фиксирован,
        чтобы сохранённое представление воспроизводилось дословно.
        """
        filters = {}
        if (self.course_filter.value or "").strip():
            filters["o_course"] = self.course_filter.value.strip()
        if (self.group_filter.value or "").strip():
            filters["o_group_name"] = self.group_filter.value.strip()
        for prefix, column in (("dob_", "o_date_of_birth"),
                               ("score_", "da_summary_score")):
            lo = getattr(self, f"{prefix}from").value or ""
            hi = getattr(self, f"{prefix}to").value or ""
            if lo.strip():
                filters[f"{column}_from"] = lo.strip()
            if hi.strip():
                filters[f"{column}_to"] = hi.strip()
        return filters

    def _set_range_fields(self, filters: dict):
        """Заполняет поля диапазонов из словаря фильтров представления."""
        self.dob_from.value = filters.get("o_date_of_birth_from", "")
        self.dob_to.value = filters.get("o_date_of_birth_to", "")
        self.score_from.value = filters.get("da_summary_score_from", "")
        self.score_to.value = filters.get("da_summary_score_to", "")

    def _apply_filter(self, e=None):
        self.page_index = 0
        self._reload()

    # Сохранённые представления ------------------------------------------------
    def _columns_dialog(self, on_confirm):
        """Многоколоночный выбор столбцов списка (подписи из _COLUMN_KEYS)."""
        checkboxes = [ft.Checkbox(label=title, value=True)
                      for title in self._COLUMN_KEYS]

        def do_ok(ev=None):
            chosen = [cb.label for cb in checkboxes if cb.value]
            self.flet_page.close(dialog)
            on_confirm(chosen)

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Столбцы таблицы"),
            content=ft.Column(checkboxes, tight=True, spacing=4),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda ev: self.flet_page.close(dialog)),
                ft.FilledButton("ОК", on_click=do_ok),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.flet_page.show_dialog(dialog)

    def _choose_columns(self, e=None):
        """Задаёт набор/порядок столбцов и сохраняет их в текущем представлении."""
        def apply_cols(chosen):
            if not chosen:
                self.notify("Нужен хотя бы один столбец.", error=True)
                return
            self.view_columns = chosen
            name = (self.view_select.value or "").strip()
            if name:      # обновляем существующее представление вместе со столбцами
                try:
                    db.save_view(name, search=self.search_field.value or "",
                                 filters=self._current_filters(),
                                 sort_by=self.sort_by, sort_desc=self.sort_desc,
                                 columns=chosen)
                except Exception as ex:
                    self.notify(f"Ошибка сохранения: {ex}", error=True)
            self._reload()
        self._columns_dialog(apply_cols)

    def _save_current_view(self, e=None):
        """Сохраняет текущие поиск/фильтры/сортировку/столбцы под именем."""
        name_field = ft.TextField(label="Название представления", width=280)

        def do_save(ev=None):
            name = (name_field.value or "").strip()
            if not name:
                self.notify("Название не может быть пустым.", error=True)
                return
            try:
                db.save_view(name, search=self.search_field.value or "",
                             filters=self._current_filters(),
                             sort_by=self.sort_by, sort_desc=self.sort_desc,
                             columns=self.view_columns)
            except Exception as ex:
                self.notify(f"Ошибка сохранения: {ex}", error=True)
                return
            self.flet_page.close(dialog)
            self._refresh_view_options()
            self.view_select.value = name
            self.notify(f"Представление «{name}» сохранено.")
            self.flet_page.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Сохранить представление"),
            content=ft.Column([
                ft.Text("Текущие поиск, фильтры и сортировка будут сохранены "
                        "под этим именем."),
                name_field,
            ], tight=True, spacing=10),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda ev: self.flet_page.close(dialog)),
                ft.FilledButton("Сохранить", on_click=do_save),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.flet_page.show_dialog(dialog)

    def _apply_view(self, e=None):
        """Восстанавливает параметры списка из выбранного представления."""
        name = (self.view_select.value or "").strip()
        if not name:
            self.notify("Выберите представление из списка.", error=True)
            return
        view = next((v for v in db.list_views() if v["name"] == name), None)
        if view is None:
            self.notify(f"Представление «{name}» не найдено.", error=True)
            return
        self.search_field.value = view.get("search") or ""
        filters = view.get("filters") or {}
        self.course_filter.value = filters.get("o_course", "")
        self.group_filter.value = filters.get("o_group_name", "")
        self._set_range_fields(filters)
        self.sort_by = view.get("sort_by")
        self.sort_desc = bool(view.get("sort_desc"))
        self.table.sort_ascending = not self.sort_desc
        # столбцы: из представления, либо стандартный набор
        cols = view.get("columns")
        known_titles = set(self._COLUMN_KEYS)
        self.view_columns = ([c for c in cols if c in known_titles]
                             if cols else None)
        self.page_index = 0
        self._reload()
        self.notify(f"Применено представление «{name}».")

    def _delete_view(self, e=None):
        name = (self.view_select.value or "").strip()
        if not name:
            self.notify("Выберите представление для удаления.", error=True)
            return
        try:
            n = db.delete_view(name)
        except Exception as ex:
            self.notify(f"Ошибка удаления: {ex}", error=True)
            return
        self._refresh_view_options()
        self.notify(f"Представление «{name}» удалено."
                    if n else f"Представление «{name}» не найдено.")
        self.flet_page.update()

    # Экспорт ----------------------------------------------------------------
    def _export(self, fmt: str, e=None):
        """Выгрузка текущего списка (с учётом поиска/фильтров) в csv/xlsx/pdf.

        В фильтрах сохраняется порядок ключей — так представление «из
        сохранённого» восстанавливается без перестановки полей.
        PDF-экспорт использует текущий набор столбцов страницы (включая
        выбор из сохранённого представления).
        """
        import datetime
        import os

        filename = f"students_{datetime.date.today():%Y%m%d_%H%M%S}.{fmt}"
        path = os.path.join(os.path.expanduser("~"), filename)
        try:
            if fmt == "pdf":
                columns = self._current_export_columns()
                n = db.export_students_pdf(
                    path, self.search_field.value or "",
                    filters=self._current_filters(), columns=columns)
            else:
                exporters = {"csv": db.export_students_csv,
                             "xlsx": db.export_students_xlsx}
                n = exporters[fmt](path, self.search_field.value or "",
                                   filters=self._current_filters())
            self.notify(f"Экспортировано {n} записей в {path}")
        except Exception as ex:
            self.status_text.value = f"Ошибка экспорта: {ex}"
            self.flet_page.update()

    def _print_report(self, e=None):
        """Отчёт по списку: PDF с применёнными фильтрами и текущими столбцами."""
        import datetime
        import os

        title = "Список студентов"
        active = self._current_filters()
        if active:
            title += " (" + ", ".join(
                f"{db.FIELD_LABELS.get(k, k)}={v}" for k, v in active.items()) + ")"
        filename = f"report_{datetime.date.today():%Y%m%d_%H%M%S}.pdf"
        path = os.path.join(os.path.expanduser("~"), filename)
        try:
            n = db.export_students_pdf(
                path, self.search_field.value or "",
                filters=active, title=title,
                columns=self._current_export_columns())
            self.notify(f"Отчёт сформирован: {path} ({n} записей)")
        except Exception as ex:
            self.notify(f"Ошибка формирования отчёта: {ex}", error=True)

    def _current_export_columns(self) -> list[str]:
        """Колонки БД для печатного отчёта — по текущему набору столбцов UI."""
        titles = self.view_columns or list(self._COLUMN_KEYS)
        return [self._COLUMN_KEYS[t] for t in titles if t in self._COLUMN_KEYS]

    # Импорт из CSV/XLSX -------------------------------------------------------
    def _import_data(self, e=None):
        """Диалог импорта: путь файла -> предпросмотр (dry-run) -> подтверждение."""
        import os

        path_field = ft.TextField(label="Путь к файлу CSV/XLSX", width=380,
                                  hint_text=os.path.join("~", "students.csv"))
        preview = ft.Text("", size=12, color="grey")

        def analyze(ev=None):
            preview.value = ""
            try:
                import import_data
                records, errors = import_data.parse_students(
                    os.path.expanduser((path_field.value or "").strip()))
            except Exception as ex:
                preview.value = f"Ошибка разбора: {ex}"
                self.flet_page.update()
                return False
            preview.value = (f"Готово к импорту: {len(records)} записей; "
                             f"ошибок: {len(errors)}."
                             + (" Пример: " + errors[0] if errors else ""))
            self.flet_page.update()
            return bool(records)

        ok_state = {"can": False}

        def do_check(ev=None):
            ok_state["can"] = analyze(ev)

        def do_import(ev=None):
            try:
                import import_data
                result = import_data.import_file(
                    os.path.expanduser((path_field.value or "").strip()),
                    dry_run=False)
            except Exception as ex:
                self.notify(f"Ошибка импорта: {ex}", error=True)
                self.flet_page.close(dialog)
                return
            self.flet_page.close(dialog)
            msg = f"Импортировано записей: {result['added']}."
            if result["errors"]:
                msg += f" Пропущено с ошибками: {len(result['errors'])}."
            self.notify(msg)
            self.page_index = 0
            self._reload()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Импорт студентов"),
            content=ft.Column([
                ft.Text("Столбцы файла сопоставляются с полями по именам "
                        "(o_surname…) или подписям (Фамилия, Имя, Курс…). "
                        "Невалидные строки не импортируются."),
                path_field,
                ft.Row([ft.TextButton("Проверить", on_click=do_check)]),
                preview,
            ], tight=True, spacing=10, width=420),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda ev: self.flet_page.close(dialog)),
                ft.FilledButton("Импортировать", on_click=do_import),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.flet_page.show_dialog(dialog)

    # Сортировка ---------------------------------------------------------------
    def _make_sorter(self, column_key: str):
        """Возвращает обработчик on_sort для колонки таблицы."""
        def handler(event):
            # Flet передаёт в событии ИТОГОвое состояние столбца (после
            # клика): если порядок изменился относительно нашего — значит
            # это реверс повторного клика; иначе трактуем событие как
            # «заданное явно» (первый клик по колонке или FakePage/тесты).
            if self.sort_by == column_key and bool(event.sort_ascending) != self.table.sort_ascending:
                self.sort_desc = not self.sort_desc  # реверс направления
            else:
                self.sort_by = column_key
                self.sort_desc = False
            self.table.sort_ascending = not self.sort_desc
            self.page_index = 0                      # сортировка — с 1-й страницы
            self._reload()
        return handler

    # Навигация по страницам -------------------------------------------------
    def _total_pages(self, total: int) -> int:
        return max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)

    def _prev_page(self, e=None):
        if self.page_index > 0:
            self.page_index -= 1
            self._reload()

    def _next_page(self, e=None):
        # защита от ухода за последнюю страницу при гонке/изменении данных
        total = db.count_students(self.search_field.value or "",
                                  filters=self._current_filters())
        if self.page_index < self._total_pages(total) - 1:
            self.page_index += 1
            self._reload()

    def _search(self):
        self.page_index = 0
        self._reload()

    def _reset_search(self, e=None):
        self.search_field.value = ""
        self.course_filter.value = ""
        self.group_filter.value = ""
        for field in (self.dob_from, self.dob_to,
                      self.score_from, self.score_to):
            field.value = ""
        self._search()

    def _edit(self, student_id: int):
        def handler(e=None):
            self.go(lambda: StudentFormPage(self.app, student_id=student_id))
        return handler

    # Резервная копия БД -------------------------------------------------------
    def _backup_db(self, e=None):
        try:
            path = db.backup_db()
            self.notify(f"Резервная копия создана: {path}")
        except Exception as ex:
            self.status_text.value = f"Ошибка создания резервной копии: {ex}"
            self.flet_page.update()

    def _restore_db(self, e=None):
        """Показывает диалог выбора копии; восстановление — только после подтверждения."""
        backups = []
        try:
            backups = db.list_backups()
        except Exception as ex:
            self.notify(f"Не удалось список копий: {ex}", error=True)
            return
        if not backups:
            self.notify("Резервные копии не найдены (папка backups пуста).",
                        error=True)
            return

        options = [ft.dropdown.Option(key=b["path"],
                                      text=f"{b['name']} "
                                           f"({b['size'] // 1024} КБ)")
                   for b in backups]
        select = ft.Dropdown(label="Копия", width=360, value=options[0].key,
                             options=options)

        def do_restore(ev=None):
            src = select.value or ""
            try:
                safety = db.restore_db(src)
            except Exception as ex:
                self.flet_page.close(dialog)
                self.notify(f"Ошибка восстановления: {ex}", error=True)
                return
            self.flet_page.close(dialog)
            # после замены БД выпадающие списки значений устарели —
            # пересоздаём страницу с актуальными данными
            self.notify(f"БД восстановлена из {os.path.basename(src)}. "
                        f"Страховочная копия текущего состояния: {safety}")
            self.go(lambda: StudentsListPage(self.app))

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Восстановление из резервной копии"),
            content=ft.Column([
                ft.Text("Внимание: текущая база будет заменена содержимым "
                        "выбранной копии. Перед перезаписью автоматически "
                        "создаётся страховочная копия текущего состояния."),
                select,
            ], tight=True, spacing=10),
            actions=[
                ft.TextButton("Отмена",
                              on_click=lambda ev: self.flet_page.close(dialog)),
                ft.FilledButton("Восстановить", icon=ft.Icons.RESTORE,
                                on_click=do_restore),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.flet_page.show_dialog(dialog)

    def _confirm_delete(self, student_id: int, full_name: str):
        """Возвращает обработчик клика по иконке удаления.

        ВАЖНО: сам диалог показывается только при НАЖАТИИ. Если бы мы
        вызывали show_dialog здесь (на этапе построения строк таблицы),
        каждое обновление списка показывало бы модальное окно.
        """
        def handler(e=None):
            def do_delete(ev=None):
                try:
                    db.delete_student(student_id)
                    msg = f"Студент {full_name} (id {student_id}) удалён."
                except Exception as ex:
                    msg = f"Ошибка удаления: {ex}"
                self.flet_page.close(dialog)
                self._reload(update=False)
                self.notify(msg)

            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Подтверждение удаления"),
                content=ft.Text(f"Удалить запись «{full_name}» (id {student_id})?"),
                actions=[
                    ft.TextButton("Отмена", on_click=lambda ev: self.flet_page.close(dialog)),
                    ft.FilledButton("Удалить", icon=ft.Icons.DELETE, on_click=do_delete),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
            self.flet_page.show_dialog(dialog)
        return handler

    def _reload(self, e=None, update: bool = True):
        search = self.search_field.value or ""
        filters = self._current_filters()
        try:
            total = db.count_students(search, filters=filters)
            pages = self._total_pages(total)
            if self.page_index >= pages:
                self.page_index = pages - 1
            students = db.get_students(
                search, limit=self.PAGE_SIZE, offset=self.page_index * self.PAGE_SIZE,
                sort_by=self.sort_by, sort_desc=self.sort_desc, filters=filters)
        except Exception as ex:
            self.status_text.value = f"Ошибка загрузки: {ex}"
            students, total, pages = [], 0, 1

        # подписи столбцов из сохранённого представления (если включены)
        columns = list(self._COLUMN_KEYS)
        if self.view_columns is not None:
            known = {t: k for t, k in self._COLUMN_KEYS.items()}
            ordered = [t for t in self.view_columns if t in known]
            ordered += [t for t in known if t not in ordered]   # новые колонки
            columns = ordered
        keys = [self._COLUMN_KEYS[t] for t in columns]

        rows = []
        for s in students:
            full_name = " ".join(x for x in
                                 (s["o_surname"], s["o_name"], s["o_lastname"]) if x)

            def _cell(value):
                return ft.DataCell(ft.Text("" if value is None else str(value)))

            rows.append(ft.DataRow(cells=[
                _cell(s[k]) for k in keys
            ] + [
                ft.DataCell(ft.Row([
                    ft.IconButton(icon=ft.Icons.EDIT, tooltip="Редактировать",
                                  on_click=self._edit(s["id"])),
                    ft.IconButton(icon=ft.Icons.DELETE, tooltip="Удалить",
                                  on_click=self._confirm_delete(s["id"], full_name)),
                ])),
            ]))
        self.table.columns = [
            ft.DataColumn(ft.Text(title),
                          on_sort=(self._make_sorter(self._COLUMN_KEYS[title])
                                   if title in self._COLUMN_KEYS else None))
            for title in columns
        ] + [ft.DataColumn(ft.Text("Действия"))]
        self.table.rows = rows
        first = self.page_index * self.PAGE_SIZE + 1 if total else 0
        last = min(total, (self.page_index + 1) * self.PAGE_SIZE)
        active_filters = self._current_filters()
        filter_note = (" Фильтры: "
                       + ", ".join(f"{db.FIELD_LABELS.get(k, k)}={v}"
                                   for k, v in active_filters.items())
                       + ".") if active_filters else ""
        self.status_text.value = f"Всего записей: {total}." + filter_note
        self.page_info.value = (f"Страница {self.page_index + 1} из {pages}"
                                f" (записи {first}–{last})") if total else "Нет записей"
        self.prev_button.disabled = self.page_index <= 0
        self.next_button.disabled = self.page_index >= pages - 1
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
        self.username: str | None = None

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
        # Автоматическая резервная копия при запуске (не чаще раза в сутки,
        # хранится 10 последних копий). Ошибки не должны блокировать вход.
        try:
            path = db.auto_backup()
            if path:
                print("Автобэкап:", path)
        except Exception as ex:
            print("Автобэкап не выполнен:", ex)
        self.show(LoginPage(self))


def run():
    app_holder: dict = {}

    def main(page: ft.Page):
        app_holder["app"] = App(page)
        app_holder["app"].main()

    ft.run(main)
