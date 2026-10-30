"""Интеграционные UI-тесты приложения «Канцлер».

Flet-контролы создаются настоящие (ft.TextField, ft.DataTable и т.д.), но
добавлять их на реальную страницу не нужно — достаточно фейкового ft.Page,
который перехватывает show_dialog/close/update. Так проверяется связка
«обработчик UI -> слой БД -> состояние контролов» без GUI.

Запуск:  python -m unittest discover tests  (из корня проекта)
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import flet as ft               # noqa: E402
import database as db           # noqa: E402
import ui                       # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_database import DbTestCase  # noqa: E402


class FakePage:
    """Минимальная замена ft.Page для headless-тестов."""

    def __init__(self):
        self.dialogs = []          # показанные диалоги/SnackBar'ы
        self.closed = []           # закрытые диалоги
        self.updates = 0
        self.title = ""
        self.padding = 0
        self.horizontal_alignment = None
        self.vertical_alignment = None
        self.theme_mode = None
        self.controls = []

    def update(self):
        self.updates += 1

    def show_dialog(self, dialog):
        self.dialogs.append(dialog)

    def close(self, dialog=None):
        self.closed.append(dialog)

    def remove_snackbars(self):
        """Убирает показанные SnackBar'ы (имитация поведения реального Flet:
        предыдущие уведомления не накапливаются в page.dialogs)."""
        self.dialogs = [d for d in self.dialogs if not isinstance(d, ft.SnackBar)]

    def clean(self):
        self.controls = []

    def add(self, *controls):
        self.controls.extend(controls)


class FakeApp:
    """Подмена App: хранит страницу/сессию, пишет последние показанные страницы."""

    def __init__(self):
        self.page = FakePage()
        self.logged_in = False
        self.username = None
        self.shown = []            # список показанных BasePage

    def show(self, page_obj):
        self.shown.append(page_obj)
        return page_obj


def _texts_of_snackbars(fake_page):
    out = []
    for d in fake_page.dialogs:
        if isinstance(d, ft.SnackBar):
            t = d.content
            out.append(t.value if isinstance(t, ft.Text) else str(t))
    return out


class UiTestCase(DbTestCase):
    BASE = {"o_surname": "Иванов", "o_name": "Иван",
            "o_lastname": "Иванович", "o_course": "2", "o_group_name": "А-101"}

    def fill_form(self, form):
        """Заполняет форму валидными значениями.

        Обязательные колонки получают значения из BASE (или безопасный
        дефолт), необязательные остаются пустыми — как на реальной форме.
        """
        defaults = {"o_age": "19"}
        for column, field in form.fields.items():
            if column in self.BASE:
                field.value = str(self.BASE[column])
            elif column in db._NOT_NULL_FIELDS and column in defaults:
                field.value = defaults[column]
            else:
                field.value = ""

    def make_app(self):
        app = FakeApp()
        return app


class TestLoginPage(UiTestCase):
    def setUp(self):
        super().setUp()
        self.app = self.make_app()
        self.login = ui.LoginPage(self.app)

    def test_login_success(self):
        self.login.username.value = "admin"
        self.login.password.value = "admin"
        self.login._login()
        self.assertTrue(self.app.logged_in)
        self.assertEqual(self.app.username, "admin")
        self.assertIsInstance(self.app.shown[-1], ui.MenuPage)

    def test_login_empty_fields(self):
        self.login.username.value = ""
        self.login.password.value = ""
        self.login._login()
        self.assertEqual(self.login.error_text.value, "Заполните все поля")
        self.assertFalse(self.app.logged_in)
        self.assertEqual(self.app.shown, [])

    def test_login_wrong_password(self):
        self.login.username.value = "admin"
        self.login.password.value = "nope"
        self.login._login()
        self.assertEqual(self.login.error_text.value,
                         "Неверное имя пользователя или пароль")
        self.assertFalse(self.app.logged_in)


class TestMenuPage(UiTestCase):
    def test_count_and_logout(self):
        db.add_student(dict(self.BASE))
        app = self.make_app()
        app.logged_in = True
        app.username = "admin"
        menu = ui.MenuPage(app)
        self.assertIn("Всего курсантов в базе: 1", menu.count_text.value)
        menu._logout()
        self.assertFalse(app.logged_in)
        self.assertIsNone(app.username)
        self.assertIsInstance(app.shown[-1], ui.LoginPage)


class TestChangePasswordPage(UiTestCase):
    def setUp(self):
        super().setUp()
        self.app = self.make_app()
        self.app.username = "admin"
        self.page_obj = ui.ChangePasswordPage(self.app)

    def test_mismatch_shows_error(self):
        self.page_obj.old_password.value = "admin"
        self.page_obj.new_password.value = "newpass"
        self.page_obj.repeat_password.value = "other"
        self.page_obj._submit()
        self.assertIn("Пароли не совпадают", self.page_obj.error_text.value)
        self.assertFalse(self.app.shown)   # навигации не было

    def test_short_password_rejected(self):
        self.page_obj.old_password.value = "admin"
        self.page_obj.new_password.value = "ab"
        self.page_obj.repeat_password.value = "ab"
        self.page_obj._submit()
        self.assertIn("не короче 4", self.page_obj.error_text.value)

    def test_wrong_current_password(self):
        self.page_obj.old_password.value = "wrong"
        self.page_obj.new_password.value = "abcd"
        self.page_obj.repeat_password.value = "abcd"
        self.page_obj._submit()
        self.assertIn("Текущий пароль указан неверно",
                      self.page_obj.error_text.value)

    def test_success_changes_password(self):
        self.page_obj.old_password.value = "admin"
        self.page_obj.new_password.value = "s3cret"
        self.page_obj.repeat_password.value = "s3cret"
        self.page_obj._submit()
        self.assertTrue(db.check_user("admin", "s3cret"))
        self.assertFalse(db.check_user("admin", "admin"))
        self.assertIsInstance(self.app.shown[-1], ui.MenuPage)


class TestStudentFormPage(UiTestCase):
    def test_save_full_form_creates_row(self):
        app = self.make_app()
        form = ui.StudentFormPage(app)
        self.fill_form(form)
        form._save()
        rows = db.get_students()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["o_surname"], "Иванов")
        self.assertIsInstance(app.shown[-1], ui.StudentsListPage)

    def test_invalid_age_shows_errors_no_row(self):
        app = self.make_app()
        form = ui.StudentFormPage(app)
        self.fill_form(form)
        form.fields["o_age"].value = "abc"
        form._save()
        self.assertIn("возраст", form.error_text.value.lower())
        self.assertEqual(db.get_student_count(), 0)
        self.assertEqual(app.shown, [])

    def test_edit_prefills_and_updates(self):
        sid = db.add_student(dict(self.BASE))
        app = self.make_app()
        form = ui.StudentFormPage(app, student_id=sid)
        self.assertEqual(form.fields["o_surname"].value, "Иванов")
        form.fields["o_group_name"].value = "Б-202"
        form._save()
        self.assertEqual(db.get_student(sid)["o_group_name"], "Б-202")


class TestStudentsListPage(UiTestCase):
    def setUp(self):
        super().setUp()
        self.app = self.make_app()
        for surname in ("Яковлев", "иванов", "Абрамов"):
            db.add_student(dict(self.BASE, o_surname=surname))
        # изоляция побочных файлов (бэкапы в BASE_DIR/backups) — временный каталог
        self._orig_base_dir = db.BASE_DIR
        db.BASE_DIR = tempfile.mkdtemp()
        self.addCleanup(setattr, db, "BASE_DIR", self._orig_base_dir)

    def _create_page(self):
        """Создаёт страницу списка и очищает счётчик диалогов: конструктор
        страницы может показать SnackBar (например, «копии не найдены»),
        тесты должны мерить только события внутри самого теста."""
        page_obj = ui.StudentsListPage(self.app)
        self.app.page.dialogs.clear()
        return page_obj

    def test_rows_rendered(self):
        page_obj = ui.StudentsListPage(self.app)
        self.assertEqual(len(page_obj.table.rows), 3)
        self.assertIn("Всего записей: 3", page_obj.status_text.value)
        # расширенное представление: 12 колонок (11 данных + «Действия»)
        self.assertEqual(len(page_obj.table.columns), 12)
        self.assertEqual(len(page_obj.table.rows[0].cells), 12)

    def test_sort_new_columns(self):
        """Сортировка по колонкам расширенного представления."""
        db.add_student(dict(self.BASE, o_surname="Петров",
                            o_date_of_birth="2001-05-04",
                            kontact_number="+7 900 000-00-01",
                            da_summary_score="250"))
        page_obj = ui.StudentsListPage(self.app)

        class Ev:
            sort_ascending = True

        page_obj._make_sorter("o_date_of_birth")(Ev())
        self.assertEqual(page_obj.sort_by, "o_date_of_birth")
        first = page_obj.table.rows[0].cells[6].content.value
        self.assertEqual(first, "2001-05-04")     # у остальных дата пуста

        # повторный клик по ДРУГОЙ колонке — новый ключ (ASC)
        page_obj._make_sorter("da_summary_score")(Ev())
        self.assertEqual(page_obj.sort_by, "da_summary_score")
        self.assertFalse(page_obj.sort_desc)      # первый клик — всегда ASC
        first = page_obj.table.rows[0].cells[10].content.value
        self.assertEqual(first, "250")            # заполненные в начале при ASC
        # третий клик по той же колонке — реверс (Flet шлёт sort_ascending=False,
        # т.к. перед кликом table.sort_ascending был True)
        Ev.sort_ascending = False
        page_obj._make_sorter("da_summary_score")(Ev())
        self.assertTrue(page_obj.sort_desc)
        first = page_obj.table.rows[0].cells[10].content.value
        self.assertEqual(first, "250")             # DESC — максимум первым

    def test_dropdown_filters_course_and_group(self):
        db.add_student(dict(self.BASE, o_surname="Курс2", o_course="3"))
        db.add_student(dict(self.BASE, o_surname="ГрБ", o_group_name="Б-202"))
        page_obj = ui.StudentsListPage(self.app)
        # в выпадающих списках есть значения из БД + «Все»
        course_keys = [o.key for o in page_obj.course_filter.options]
        self.assertIn("3", course_keys)
        group_keys = [o.key for o in page_obj.group_filter.options]
        self.assertIn("Б-202", group_keys)

        page_obj.course_filter.value = "3"
        page_obj._apply_filter()
        self.assertEqual([r.cells[1].content.value for r in page_obj.table.rows],
                         ["Курс2"])
        self.assertIn("Фильтры:", page_obj.status_text.value)

        page_obj.group_filter.value = "б-202"      # без учёта регистра
        page_obj._apply_filter()
        self.assertEqual(len(page_obj.table.rows), 0)  # пересечения нет

        page_obj._reset_search(None)               # сброс очищает и фильтры
        self.assertEqual(len(page_obj.table.rows), 5)
        self.assertNotIn("Фильтры:", page_obj.status_text.value)

    def test_backup_button_creates_copy(self):
        # копия делается из файла, на который указывает db.DB_PATH;
        # в тестовой среде это temp-БД текущего теста — проверяем кнопкой UI,
        # что обработчик создаёт файл и показывает SnackBar.
        page_obj = ui.StudentsListPage(self.app)

        def _find_button(controls):
            for c in controls:
                if isinstance(c, ft.FilledButton):
                    # content у FilledButton — обычная строка (не ft.Text)
                    text = getattr(c.content, "value", c.content)
                    if text == "Резервная копия":
                        return c
                for attr in ("controls",):
                    inner = getattr(c, attr, None)
                    if inner:
                        found = _find_button(inner)
                        if found:
                            return found
            return None

        btn = _find_button(page_obj.controls)
        self.assertIsNotNone(btn)
        btn.on_click(None)
        backups = db.list_backups()
        self.assertEqual(len(backups), 1)
        self.assertTrue(os.path.exists(backups[0]["path"]))
        snackbars = _texts_of_snackbars(self.app.page)
        self.assertTrue(any("Резервная копия создана" in s
                            for s in snackbars))

    def test_sort_click_toggles_and_resets_page(self):
        page_obj = ui.StudentsListPage(self.app)
        page_obj.page_index = 1                     # искусственно «ушли» вперёд

        class Ev:  # событие on_sort из Flet
            sort_ascending = True
        page_obj._make_sorter("o_surname")(Ev())
        self.assertEqual(page_obj.sort_by, "o_surname")
        self.assertFalse(page_obj.sort_desc)
        self.assertEqual(page_obj.page_index, 0)    # сброс страницы
        first = page_obj.table.rows[0].cells[1].content.value
        self.assertEqual(first, "Абрамов")

        Ev.sort_ascending = False                   # второй клик — реверс
        page_obj._make_sorter("o_surname")(Ev())
        self.assertTrue(page_obj.sort_desc)
        first = page_obj.table.rows[0].cells[1].content.value
        self.assertEqual(first, "Яковлев")

    def test_pagination_next_prev(self):
        for i in range(30):
            db.add_student(dict(self.BASE, o_surname=f"Ф{i:03d}"))
        page_obj = ui.StudentsListPage(self.app)   # всего 33 записи (3 + 30)
        self.assertEqual(len(page_obj.table.rows), page_obj.PAGE_SIZE)
        page_obj._next_page()
        self.assertEqual(page_obj.page_index, 1)
        self.assertEqual(len(page_obj.table.rows), 33 - page_obj.PAGE_SIZE)
        page_obj._next_page()                       # за последней страницей
        self.assertEqual(page_obj.page_index, 1)
        page_obj._prev_page()
        self.assertEqual(page_obj.page_index, 0)

    def test_search_filters_rows(self):
        page_obj = ui.StudentsListPage(self.app)
        page_obj.search_field.value = "абрам"
        page_obj._search()
        self.assertEqual(len(page_obj.table.rows), 1)
        self.assertEqual(page_obj.table.rows[0].cells[1].content.value,
                         "Абрамов")
        page_obj._reset_search(None)
        self.assertEqual(len(page_obj.table.rows), 3)

    def test_export_csv_xlsx_pdf_to_tmp_home(self):
        home = tempfile.mkdtemp()
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = home
        try:
            page_obj = ui.StudentsListPage(self.app)
            for fmt, ext in (("csv", ".csv"), ("xlsx", ".xlsx"),
                             ("pdf", ".pdf")):
                page_obj._export(fmt)
            files = sorted(os.listdir(home))
            self.assertEqual(len(files), 3)
            self.assertTrue(all(f.endswith(e) for f, e in
                                zip(sorted(files), sorted(ext for _, ext in
                                                        [("c", ".csv"),
                                                         ("x", ".xlsx"),
                                                         ("p", ".pdf")]))))
            snackbars = _texts_of_snackbars(self.app.page)
            self.assertEqual(len(snackbars), 3)
            self.assertTrue(all("Экспортировано 3" in s for s in snackbars))
        finally:
            if old_home is not None:
                os.environ["HOME"] = old_home

    def test_no_dialog_shown_on_render(self):
        """Диалог удаления показывается только по клику, не при отрисовке."""
        page_obj = ui.StudentsListPage(self.app)
        self.assertEqual(self.app.page.dialogs, [])

    def test_delete_requires_confirmation_then_removes(self):
        page_obj = ui.StudentsListPage(self.app)
        sid = db.get_students()[0]["id"]
        # _confirm_delete возвращает обработчик; диалог появляется только после клика
        handler = page_obj._confirm_delete(sid, "Кто-то")
        self.assertEqual(self.app.page.dialogs, [])   # пока не было клика
        handler(None)
        dialog = self.app.page.dialogs[-1]
        self.assertIsInstance(dialog, ft.AlertDialog)
        self.assertIn("Подтверждение", dialog.title.value)
        # кнопка «Удалить» — последняя в actions
        delete_btn = dialog.actions[-1]
        delete_btn.on_click(None)
        self.assertIsNone(db.get_student(sid))
        self.assertEqual(len(page_obj.table.rows), 2)

    def test_cancel_does_not_delete(self):
        page_obj = ui.StudentsListPage(self.app)
        sid = db.get_students()[0]["id"]
        handler = page_obj._confirm_delete(sid, "Кто-то")
        handler(None)                                  # клик по иконке -> диалог
        dialog = self.app.page.dialogs[-1]
        cancel_btn = dialog.actions[0]
        cancel_btn.on_click(None)
        self.assertIsNotNone(db.get_student(sid))
        self.assertIn(dialog, self.app.page.closed)

    # --- диапазонные фильтры ------------------------------------------------
    def test_range_filters_in_ui(self):
        db.add_student(dict(self.BASE, o_surname="Старший",
                            o_date_of_birth="2000-02-02", da_summary_score="300"))
        db.add_student(dict(self.BASE, o_surname="Младший",
                            o_date_of_birth="2005-06-06", da_summary_score="150"))
        page_obj = ui.StudentsListPage(self.app)       # 5 записей всего
        page_obj.dob_from.value = "2001-01-01"
        page_obj.score_to.value = "200"
        page_obj._apply_filter()
        surnames = [r.cells[1].content.value for r in page_obj.table.rows]
        self.assertEqual(surnames, ["Младший"])        # пересечение обеих границ
        self.assertIn("Фильтры:", page_obj.status_text.value)  # примечание активно
        # «Сброс» очищает и диапазоны
        page_obj._reset_search(None)
        self.assertEqual(len(page_obj.table.rows), 5)
        self.assertEqual(page_obj.dob_from.value, "")

    def test_export_uses_current_range_filters(self):
        db.add_student(dict(self.BASE, o_surname="Высокий",
                            da_summary_score="290"))
        home = tempfile.mkdtemp()
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = home
        try:
            page_obj = ui.StudentsListPage(self.app)   # 4 записи
            page_obj.score_from.value = "250"
            page_obj._apply_filter()
            page_obj._export("csv")
            files = [f for f in os.listdir(home) if f.endswith(".csv")]
            self.assertEqual(len(files), 1)
            with open(os.path.join(home, files[0]), encoding="utf-8-sig") as f:
                lines = [ln.split(";")[1] for ln in f.read().splitlines()[1:]]
            self.assertEqual(lines, ["Высокий"])       # только он проходит фильтр
            snackbars = _texts_of_snackbars(self.app.page)
            self.assertTrue(any("Экспортировано 1" in s for s in snackbars))
        finally:
            if old_home is not None:
                os.environ["HOME"] = old_home

    # --- сохранённые представления --------------------------------------------
    def test_save_apply_delete_view_flow(self):
        db.add_student(dict(self.BASE, o_surname="Курс3", o_course="3"))
        page_obj = ui.StudentsListPage(self.app)
        # сохраняем текущее состояние через диалог
        page_obj.course_filter.value = "3"
        page_obj._apply_filter()
        page_obj._save_current_view()
        dialog = self.app.page.dialogs[-1]
        name_field = dialog.content.controls[1]
        name_field.value = "Третьи"
        dialog.actions[-1].on_click(None)              # «Сохранить»
        self.assertEqual([v["name"] for v in db.list_views()], ["Третьи"])
        self.assertIn("Представление", _texts_of_snackbars(self.app.page)[-1])

        # новая страница: применяем представление из выпадающего списка
        page2 = ui.StudentsListPage(self.app)
        keys = [o.key for o in page2.view_select.options]
        self.assertIn("Третьи", keys)
        page2.view_select.value = "Третьи"
        page2._apply_view()
        self.assertEqual(page2.course_filter.value, "3")
        self.assertEqual([r.cells[1].content.value for r in page2.table.rows],
                         ["Курс3"])

        # удаление
        page2.view_select.value = "Третьи"
        page2._delete_view()
        self.assertEqual(db.list_views(), [])

    def test_apply_view_without_selection_notifies_error(self):
        page_obj = ui.StudentsListPage(self.app)
        before = len(self.app.page.dialogs)
        page_obj.view_select.value = ""
        page_obj._apply_view()
        snackbars = _texts_of_snackbars(self.app.page)[before:]
        self.assertTrue(any("Выберите представление" in s for s in snackbars))

    def test_save_view_empty_name_rejected(self):
        page_obj = ui.StudentsListPage(self.app)
        page_obj._save_current_view()
        dialog = self.app.page.dialogs[-1]
        dialog.content.controls[1].value = "   "
        dialog.actions[-1].on_click(None)
        self.assertEqual(db.list_views(), [])          # ничего не сохранено

    # --- восстановление из копии ----------------------------------------------
    def _find_button_by_text(self, controls, text):
        for c in controls:
            if isinstance(c, ft.FilledButton):
                value = getattr(c.content, "value", c.content)
                if value == text:
                    return c
            inner = getattr(c, "controls", None)
            if inner:
                found = self._find_button_by_text(inner, text)
                if found:
                    return found
        return None

    def test_restore_button_flow(self):
        page_obj = ui.StudentsListPage(self.app)       # 3 записи (из setUp класса?)
        # создаём копию кнопкой
        btn = self._find_button_by_text(page_obj.controls, "Резервная копия")
        self.assertIsNotNone(btn)
        btn.on_click(None)
        src = db.list_backups()[0]["path"]
        # добавляем лишнего студента — его быть не должно после восстановления
        db.add_student(dict(self.BASE, o_surname="Новый"))
        count_before = db.get_student_count()

        btn2 = self._find_button_by_text(page_obj.controls, "Восстановить из копии")
        self.assertIsNotNone(btn2)
        btn2.on_click(None)
        dialog = self.app.page.dialogs[-1]
        self.assertIsInstance(dialog, ft.AlertDialog)
        select = dialog.content.controls[1]
        self.assertIn(src, [o.key for o in select.options])
        select.value = src
        dialog.actions[-1].on_click(None)              # «Восстановить»
        self.assertLess(db.get_student_count(), count_before)
        found = [s["o_surname"] for s in db.get_students(search="Новый")]
        self.assertEqual(found, [])                    # «Новый» откатился
        # после восстановления показана свежая страница списка
        self.assertIsInstance(self.app.shown[-1], ui.StudentsListPage)

    def test_restore_button_without_backups_notifies(self):
        import shutil
        backups_dir = os.path.join(db.BASE_DIR, "backups")
        if os.path.isdir(backups_dir):
            shutil.rmtree(backups_dir)              # гарантируем отсутствие копий
        self.assertEqual(db.list_backups(), [])
        # _create_page очищает счётчик диалогов после конструктора страницы:
        # иначе уведомление самого теста смешивается с «остатками» от setUp
        page_obj = self._create_page()
        btn = self._find_button_by_text(page_obj.controls, "Восстановить из копии")
        self.app.page.dialogs.clear()   # фиксируем состояние ТОЛЬКО на время клика
        btn.on_click(None)
        new_dialogs = [d for d in self.app.page.dialogs
                       if not isinstance(d, ft.SnackBar)]
        self.assertEqual(new_dialogs, [])          # диалог выбора НЕ показан
        snackbars = _texts_of_snackbars(self.app.page)
        self.assertTrue(any("не найдены" in s for s in snackbars))


if __name__ == "__main__":
    unittest.main()
