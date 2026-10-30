"""Тесты сортировки столбцов, опциональной коллации PyICU и экспорта XLSX/PDF.

Запуск:  python -m unittest discover tests  (из корня проекта)
"""

import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database as db          # noqa: E402
import sorting                 # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_database import DbTestCase  # noqa: E402


class TestOrderBySql(unittest.TestCase):
    """Проверка генерируемого ORDER BY без обращения к БД."""

    def test_whitelist_rejects_unknown_and_injection(self):
        # неизвестная колонка / попытка инъекции -> порядок по умолчанию
        for bad in ("evil", "o_surname; DROP TABLE students", "", None,
                    "1=1"):
            sql = db._build_order_by(bad, False)
            self.assertEqual(sql, "ORDER BY o_surname, o_name, id")

    def test_id_column_sortable(self):
        # расширенное представление: сортировка по id поддержана явно
        self.assertEqual(db._build_order_by("id", False), "ORDER BY id ASC")
        self.assertEqual(db._build_order_by("id", True), "ORDER BY id DESC")

    def test_text_column_uses_collation(self):
        sql = db._build_order_by("o_surname", False)
        if db._USE_ICU:
            self.assertIn(f"COLLATE {sorting._COLLATION_NAME}", sql)
        else:
            # фолбэк без ICU — свёртка регистра/ё через lower_ru
            self.assertIn("lower_ru(o_surname)", sql)
        self.assertTrue(sql.endswith("ASC, id"))
        # пустые значения уходят в конец через флаг «заполненности»
        self.assertIn("o_surname IS NULL OR CAST(o_surname AS TEXT)=''", sql)

    def test_integer_column_numeric(self):
        sql = db._build_order_by("o_course", True)
        self.assertIn("o_course DESC", sql)
        self.assertTrue(sql.endswith(", id"))   # NULL-флаг первым, NULLS не нужен


class TestSortingInDb(DbTestCase):
    ROWS = [("Яковлев", "А", None), ("иванов", "Б", 3),
            ("Абрамов", "В", 2), ("Ёжов", "Г", None)]

    def setUp(self):
        super().setUp()
        for surm, group, age in self.ROWS:
            db.add_student({"o_surname": surm, "o_name": "Тест",
                            "o_lastname": "Тестович", "o_course": "1",
                            "o_group_name": group, "o_age": str(age)
                            if age is not None else ""})

    def test_asc_desc_by_surname(self):
        asc = [r["o_surname"] for r in db.get_students(sort_by="o_surname")]
        desc = [r["o_surname"] for r in
                db.get_students(sort_by="o_surname", sort_desc=True)]
        self.assertEqual(asc, list(reversed(desc)))

    def test_human_order_cyrillic(self):
        """Сортировка «как в словаре»: А..Я без учёта регистра.

        Ё: при включённом PyICU идёт после Е (современная русская collation),
        в фолбэке lower_ru сворачивается в Е. Регистр не важен в обоих случаях.
        """
        asc = [r["o_surname"] for r in db.get_students(sort_by="o_surname")]
        if db._USE_ICU:
            expected = ["Абрамов", "иванов", "Ёжов", "Яковлев"]
        else:
            expected = ["Абрамов", "Ёжов", "иванов", "Яковлев"]  # ё->е: еж < ив
        self.assertEqual(asc, expected)
        # инварианты, верные для обеих реализаций:
        self.assertEqual(asc[0], "Абрамов")     # А — начало алфавита
        self.assertEqual(asc[-1], "Яковлев")    # Я — конец
        self.assertIn("иванов", asc)            # строчная кириллица не в хвосте (BINARY-ловушка)

    def test_nulls_always_last_for_integers(self):
        ages = [(r["o_surname"], r["o_age"]) for r in
                db.get_students(sort_by="o_age")]
        self.assertIsNone(ages[-1][1])          # NULL в конце при ASC
        self.assertIsNotNone(ages[0][1])
        ages_d = [r["o_age"] for r in
                  db.get_students(sort_by="o_age", sort_desc=True)]
        self.assertIsNone(ages_d[-1])           # NULL остаётся в конце при DESC
        self.assertIsNotNone(ages_d[0])

    def test_empty_text_values_last_both_directions(self):
        """Пустые TEXT-значения — всегда в конце, и при ASC, и при DESC."""
        db.add_student({"o_surname": "Б", "o_name": "Т", "o_lastname": "Т",
                        "o_course": "1", "o_group_name": "Г",
                        "o_date_of_birth": ""})   # будет NULL
        db.add_student({"o_surname": "В", "o_name": "Т", "o_lastname": "Т",
                        "o_course": "1", "o_group_name": "Д",
                        "o_date_of_birth": "2001-05-04"})  # заполненная дата
        asc = [r["o_date_of_birth"] for r in
               db.get_students(sort_by="o_date_of_birth")]
        desc = [r["o_date_of_birth"] for r in
                db.get_students(sort_by="o_date_of_birth", sort_desc=True)]
        self.assertIsNone(asc[-1])              # без флага IS NULL '' всплыл бы первым
        self.assertEqual(asc[0], "2001-05-04")
        self.assertIsNone(desc[-1])
        self.assertEqual(desc[0], "2001-05-04")

    def test_injection_via_sort_by_is_harmless(self):
        rows = db.get_students(sort_by="o_surname; DROP TABLE students")
        self.assertEqual(len(rows), len(self.ROWS))   # таблица цела

    def test_sort_by_id(self):
        ids_asc = [r["id"] for r in db.get_students(sort_by="id")]
        self.assertEqual(ids_asc, sorted(ids_asc))
        ids_desc = [r["id"] for r in
                    db.get_students(sort_by="id", sort_desc=True)]
        self.assertEqual(ids_desc, sorted(ids_desc, reverse=True))


class TestFilters(DbTestCase):
    def setUp(self):
        super().setUp()
        db.add_student({"o_surname": "А", "o_name": "Б", "o_lastname": "В",
                        "o_course": "1", "o_group_name": "А-101"})
        db.add_student({"o_surname": "Г", "o_name": "Д", "o_lastname": "Е",
                        "o_course": "2", "o_group_name": "б-202"})
        db.add_student({"o_surname": "Ж", "o_name": "З", "o_lastname": "И",
                        "o_course": "2", "o_group_name": "А-101"})

    def test_filter_by_course(self):
        rows = db.get_students(filters={"o_course": "2"})
        self.assertEqual({r["o_surname"] for r in rows}, {"Г", "Ж"})
        self.assertEqual(db.count_students(filters={"o_course": "2"}), 2)

    def test_filter_by_group_case_insensitive(self):
        # «Б-202» в верхнем регистре находит группу «б-202»
        rows = db.get_students(filters={"o_group_name": "Б-202"})
        self.assertEqual([r["o_surname"] for r in rows], ["Г"])

    def test_filter_combined_with_search(self):
        rows = db.get_students(search="а", filters={"o_course": "1"})
        self.assertEqual([r["o_surname"] for r in rows], ["А"])

    def test_empty_and_unknown_filters_ignored(self):
        rows = db.get_students(filters={"o_course": "",
                                        "evil; DROP TABLE students": "1"})
        self.assertEqual(len(rows), 3)          # ничего не отфильтровано
        self.assertEqual(db.count_students(filters=None), 3)

    def test_distinct_values_for_dropdown(self):
        self.assertEqual(db.distinct_values("o_course"), ["1", "2"])
        groups = db.distinct_values("o_group_name")
        self.assertEqual(sorted(groups), sorted(["А-101", "б-202"]))
        with self.assertRaises(ValueError):
            db.distinct_values("evil")

    def test_export_respects_filters(self):
        import tempfile
        home = tempfile.mkdtemp()
        path = os.path.join(home, "s.csv")
        n = db.export_students_csv(path, filters={"o_course": "2"})
        self.assertEqual(n, 2)
        with open(path, encoding="utf-8-sig") as f:
            content = f.read()
        self.assertIn("Г", content)
        self.assertNotIn("А;", content.splitlines()[1])  # курс 1 не попал


class TestBackup(DbTestCase):
    def test_backup_creates_valid_copy(self):
        db.add_student({"o_surname": "Т", "o_name": "Т", "o_lastname": "Т",
                        "o_course": "1", "o_group_name": "Г-1"})
        dest_dir = tempfile.mkdtemp()
        path = db.backup_db(dest_dir)
        self.assertTrue(os.path.exists(path))
        # копия — рабочая БД с теми же данными
        conn = sqlite3.connect(path)
        try:
            n = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(n, 1)

    def test_list_backups_sorted(self):
        dest_dir = tempfile.mkdtemp()
        p1 = db.backup_db(dest_dir)
        os.utime(p1, (0, 0))                     # «старая» копия
        p2 = db.backup_db(dest_dir)
        items = db.list_backups(dest_dir)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["path"], p2)   # новые — первыми
        self.assertGreater(items[0]["size"], 0)

    def test_list_backups_missing_dir(self):
        self.assertEqual(
            db.list_backups(tempfile.mkdtemp()), [])


class TestRestore(DbTestCase):
    """Восстановление рабочей БД из резервной копии."""

    BASE = {"o_surname": "Т", "o_name": "Т", "o_lastname": "Т",
            "o_course": "1", "o_group_name": "Г-1"}

    def test_restore_replaces_working_db(self):
        db.add_student(dict(self.BASE, o_surname="До"))
        src = db.backup_db()                    # копия «состояния До»
        db.add_student(dict(self.BASE, o_surname="После"))
        self.assertEqual(db.get_student_count(), 2)
        safety = db.restore_db(src)             # откат к «До»
        self.assertEqual(db.get_student_count(), 1)
        self.assertEqual(db.get_students()[0]["o_surname"], "До")
        # страховочная копия состояния «на момент восстановления» создана
        self.assertTrue(os.path.isfile(safety))
        conn = sqlite3.connect(safety)
        try:
            n = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(n, 2)

    def test_restore_rejects_invalid_file(self):
        bad = tempfile.mktemp(suffix=".db")
        with open(bad, "w") as f:
            f.write("это не база данных")
        try:
            with self.assertRaises(ValueError):
                db.restore_db(bad)
            with self.assertRaises(ValueError):
                db.restore_db("/nonexistent/path/file.db")
        finally:
            os.unlink(bad)
        # содержимое рабочей БД не пострадало
        self.assertEqual(db.get_student_count(), 0)

    def test_is_backup_db_checks_students_table(self):
        tmp = tempfile.mktemp(suffix=".db")
        conn = sqlite3.connect(tmp)
        conn.execute("CREATE TABLE other (x)")
        conn.commit()
        conn.close()
        self.assertFalse(db._is_backup_db(tmp))     # валидный SQLite, но без students
        os.unlink(tmp)
        self.assertFalse(db._is_backup_db(""))      # пустой путь
        good = db.backup_db()
        self.assertTrue(db._is_backup_db(good))


class TestRangeFilters(DbTestCase):
    """Фильтрация по диапазону дат (TEXT ISO) и чисел (INTEGER)."""

    def _seed(self):
        base = {"o_name": "И", "o_lastname": "О", "o_course": "2",
                "o_group_name": "А-101"}
        db.add_student(dict(base, o_surname="Ранний",
                            o_date_of_birth="1999-05-01", da_summary_score="150"))
        db.add_student(dict(base, o_surname="Средний",
                            o_date_of_birth="2002-01-01", da_summary_score="220"))
        db.add_student(dict(base, o_surname="Поздний",
                            o_date_of_birth="2005-12-31", da_summary_score="280"))
        db.add_student(dict(base, o_surname="БезДанных"))   # NULL-и

    def _names(self, filters):
        return sorted(r["o_surname"] for r in db.get_students(filters=filters))

    def test_dob_between(self):
        self._seed()
        got = self._names({"o_date_of_birth_from": "2000-01-01",
                           "o_date_of_birth_to": "2004-12-31"})
        self.assertEqual(got, ["Средний"])

    def test_dob_open_bounds(self):
        self._seed()
        self.assertEqual(self._names({"o_date_of_birth_from": "2002-01-01"}),
                         ["Поздний", "Средний"])       # sorted(): П < С
        self.assertEqual(self._names({"o_date_of_birth_to": "2002-01-01"}),
                         ["Ранний", "Средний"])

    def test_integer_range_and_null_excluded(self):
        self._seed()
        self.assertEqual(self._names({"da_summary_score_from": "200",
                                      "da_summary_score_to": "260"}),
                         ["Средний"])
        # только нижняя граница — «БезДанных» (NULL) отсекается
        self.assertNotIn("БезДанных", self._names({"da_summary_score_from": "1"}))

    def test_range_tuple_syntax(self):
        self._seed()
        self.assertEqual(self._names({"range:o_date_of_birth":
                                      ("2000-01-01", "2005-12-31")}),
                         ["Поздний", "Средний"])
        self.assertEqual(self._names({"range:da_summary_score":
                                      {"from": 250, "to": None}}),
                         ["Поздний"])

    def test_garbage_bounds_ignored(self):
        self._seed()
        self.assertEqual(len(self._names({"da_summary_score_from": "abc"})), 4)
        self.assertEqual(len(self._names({"o_date_of_birth_from": "  "})), 4)

    def test_unknown_column_in_range_ignored(self):
        self._seed()
        self.assertEqual(len(self._names({"evil_from": "1", "id_to": "5"})), 4)

    def test_range_combined_with_exact_and_search(self):
        self._seed()
        got = self._names({"o_course": "2",
                           "o_date_of_birth_from": "2000-01-01"})
        self.assertEqual(got, ["Поздний", "Средний"])
        self.assertEqual(db.count_students(
            search="средн",
            filters={"o_date_of_birth_from": "2000-01-01"}), 1)

    def test_export_respects_range_filters(self):
        self._seed()
        path = tempfile.mktemp(suffix=".csv")
        try:
            n = db.export_students_csv(
                path, filters={"da_summary_score_from": "200"})
            self.assertEqual(n, 2)               # Средний и Поздний
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
            self.assertIn("Средний", text)
            self.assertNotIn("Ранний", text)
        finally:
            os.unlink(path)


class TestSavedViews(DbTestCase):
    """Сохранённые представления списка (search/filters/sort)."""

    def test_save_list_delete_roundtrip(self):
        vid = db.save_view("Баллы>=200", search="ива",
                           filters={"o_course": "2", "unknown_col": "x"},
                           sort_by="da_summary_score", sort_desc=True)
        views = db.list_views()
        self.assertEqual(len(views), 1)
        v = views[0]
        self.assertEqual(v["name"], "Баллы>=200")
        self.assertEqual(v["search"], "ива")
        self.assertEqual(v["filters"], {"o_course": "2"})   # неизвестная колонка выброшена
        self.assertEqual(v["sort_by"], "da_summary_score")
        self.assertTrue(v["sort_desc"])
        self.assertGreater(vid, 0)
        self.assertEqual(db.delete_view("Баллы>=200"), 1)
        self.assertEqual(db.list_views(), [])

    def test_save_upserts_same_name(self):
        db.save_view("Мои", search="a")
        db.save_view("Мои", search="b", sort_by="o_surname")
        views = db.list_views()
        self.assertEqual(len(views), 1)
        self.assertEqual(views[0]["search"], "b")
        self.assertEqual(views[0]["sort_by"], "o_surname")

    def test_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            db.save_view("   ")

    def test_invalid_sort_by_dropped(self):
        db.save_view("V", sort_by="; DROP TABLE students")
        self.assertIsNone(db.list_views()[0]["sort_by"])

    def test_view_can_be_applied_as_filters(self):
        """Представление воспроизводит выборку: фильтры из него работают как живые."""
        base = {"o_name": "И", "o_lastname": "О", "o_group_name": "А"}
        db.add_student(dict(base, o_surname="А", o_course="1"))
        db.add_student(dict(base, o_surname="Б", o_course="2"))
        db.save_view("Курс2", filters={"o_course": "2"})
        v = db.list_views()[0]
        rows = db.get_students(v["search"], filters=v["filters"],
                               sort_by=v["sort_by"], sort_desc=v["sort_desc"])
        self.assertEqual([r["o_surname"] for r in rows], ["Б"])


class TestCollationFunctions(unittest.TestCase):
    def test_fold_wraps_column_for_case_insensitive_compare(self):
        conn = sqlite3.connect(":memory:")
        sorting.register_collation(conn)
        if not db._USE_ICU:
            conn.create_function("lower_ru", 1, db._lower_ru)
        expr = db._fold("?")          # SQL-выражение свёртки над колонкой
        a = conn.execute(f"SELECT {expr}", ("ЁЖИК",)).fetchone()[0]
        b = conn.execute(f"SELECT {expr}", ("ежик",)).fetchone()[0]
        self.assertEqual(a, b)        # 'ЁЖИК' и 'ежик' сворачиваются одинаково
        self.assertEqual(db._lower_ru("ЁЖИК"), db._lower_ru("ежик"))

    def test_search_latin_and_cyrillic_case_insensitive(self):
        conn = sqlite3.connect(":memory:")
        sorting.register_collation(conn)
        if not db._USE_ICU:
            conn.create_function("lower_ru", 1, db._lower_ru)
        conn.execute("CREATE TABLE t (o_surname TEXT, o_name TEXT,"
                     " o_lastname TEXT, o_group_name TEXT)")
        conn.execute("INSERT INTO t VALUES ('Ivanov','Petr','',"
                     "'A-1'), ('Ёжиков','Иван','','Б-2')")
        for needle, want in (("ivan", 1), ("IVANOV", 1), ("ёжик", 1),
                             ("ЁЖИК", 1), (" nonexistent", 0)):
            cond, params = db._build_search_cond(needle)
            n = conn.execute(
                f"SELECT COUNT(*) FROM t WHERE {cond}", params).fetchone()[0]
            self.assertEqual(n, want, f"search={needle!r}")


class TestExportFiles(DbTestCase):
    def setUp(self):
        super().setUp()
        db.add_student({"o_surname": "Иванов", "o_name": "Иван",
                        "o_lastname": "Иванович", "o_course": "2",
                        "o_group_name": "А-101"})

    def _rows(self):
        return [tuple(r[c] for c in db.STUDENT_COLUMNS)
                for r in db.get_students()]

    def test_xlsx_export(self):
        openpyxl = __import__("openpyxl")
        path = tempfile.mktemp(suffix=".xlsx")
        try:
            n = db.export_students_xlsx(path)
            self.assertEqual(n, 1)
            wb = openpyxl.load_workbook(path)
            ws = wb.active
            header = [c.value for c in next(ws.iter_rows(max_row=1))]
            self.assertIn("Фамилия", header)
            self.assertEqual(ws.max_row, 2)   # шапка + 1 запись
        finally:
            os.unlink(path)

    def test_pdf_export(self):
        path = tempfile.mktemp(suffix=".pdf")
        try:
            n = db.export_students_pdf(path)
            self.assertEqual(n, 1)
            with open(path, "rb") as f:
                self.assertEqual(f.read(5), b"%PDF-")
            self.assertGreater(os.path.getsize(path), 1000)
        finally:
            os.unlink(path)

    def test_csv_export_still_works(self):
        path = tempfile.mktemp(suffix=".csv")
        try:
            n = db.export_students_csv(path)
            self.assertEqual(n, 1)
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
            self.assertIn("Иванов", text)
        finally:
            os.unlink(path)



class TestAutoBackup(DbTestCase):
    """Автоматическое резервное копирование при запуске + ротация."""

    def setUp(self):
        super().setUp()
        self._orig_base_dir = db.BASE_DIR
        db.BASE_DIR = tempfile.mkdtemp()
        self.addCleanup(setattr, db, "BASE_DIR", self._orig_base_dir)

    def _auto_dir(self):
        return os.path.join(db.BASE_DIR, db.AUTO_BACKUP_SUBDIR)

    def test_first_run_creates_copy(self):
        path = db.auto_backup()
        self.assertIsNotNone(path)
        self.assertTrue(os.path.exists(path))
        self.assertIn("auto_", os.path.basename(path))
        # копия читается и содержит students
        self.assertTrue(db._is_backup_db(path))

    def test_second_run_within_day_skips(self):
        first = db.auto_backup()
        self.assertIsNotNone(first)
        second = db.auto_backup()          # не чаще раза в сутки
        self.assertIsNone(second)
        self.assertEqual(len(os.listdir(self._auto_dir())), 1)

    def test_max_age_hours_override_creates_new(self):
        db.auto_backup()
        again = db.auto_backup(max_age_hours=0.0)   # «копия устарела» -> новая
        self.assertIsNotNone(again)
        self.assertNotEqual(again, db.auto_backup.__defaults__ and None)

    def test_rotation_keeps_only_n(self):
        # имена автокопий содержат метку времени до секунд — при быстром
        # цикле несколько копий получают одно имя; фиксируем разные mtime
        auto_dir = self._auto_dir()
        names = []
        for i in range(5):
            path = db.auto_backup(keep=3, max_age_hours=0.0)
            if path:
                names.append(path)
                os.utime(path, (1_700_000_000 + i * 3600,) * 2)
        files = sorted(f for f in os.listdir(auto_dir) if f.endswith(".db"))
        self.assertEqual(len(files), 3)
        # удалены именно самые старые (по mtime)
        remaining_mtimes = sorted(os.path.getmtime(os.path.join(auto_dir, f))
                                  for f in files)
        self.assertEqual(remaining_mtimes[-1], 1_700_000_000 + 4 * 3600)


class TestImportData(DbTestCase):
    """Импорт студентов из CSV/XLSX (dry-run, валидация, фактическая запись)."""

    def setUp(self):
        super().setUp()
        import import_data
        self.import_data = import_data

    def _write_csv(self, text, encoding="utf-8"):
        fd, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode(encoding))
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        return path

    def test_import_csv_by_labels_dry_run_then_commit(self):
        path = self._write_csv(
            "Фамилия;Имя;Отчество;Курс;Группа\n"
            "Петров;Пётр;Петрович;3;Б-202\n"
            "Сидоров;Сидор;Сидорович;1;В-303\n")
        res = self.import_data.import_file(path, dry_run=True)
        self.assertEqual(res["total"], 2)
        self.assertEqual(res["errors"], [])
        self.assertNotIn("added", res)                 # dry-run ничего не пишет
        self.assertEqual(db.count_students(), 0)
        res = self.import_data.import_file(path, dry_run=False)
        self.assertEqual(res["added"], 2)
        self.assertEqual(db.count_students(), 2)
        rows = db.get_students("Петров")
        self.assertEqual(rows[0]["o_group_name"], "Б-202")

    def test_cp1251_encoding_and_comma_delimiter(self):
        path = self._write_csv(
            "o_surname,o_name,o_lastname,o_course,o_group_name\n"
            "Смирнов,Иван,Иванович,2,Г-404\n", encoding="cp1251")
        res = self.import_data.import_file(path, dry_run=False)
        self.assertEqual(res["added"], 1)

    def test_invalid_rows_reported_not_written(self):
        path = self._write_csv(
            "Фамилия;Имя;Отчество;Курс;Группа;Возраст\n"
            "OK;Иван;Иванович;2;А-1;20\n"
            "Bad;Иван;Иванович;2;А-1;abc!\n")
        res = self.import_data.import_file(path, dry_run=False)
        self.assertEqual(res["added"], 1)
        self.assertEqual(len(res["errors"]), 1)
        self.assertIn("строка 3", res["errors"][0])

    def test_missing_required_column_rejected(self):
        path = self._write_csv("Фамилия;Заметки\nИкс;--\n")
        with self.assertRaises(ValueError) as ctx:
            self.import_data.parse_students(path)
        self.assertIn("обязательные столбцы", str(ctx.exception))

    def test_unsupported_format(self):
        with self.assertRaises(ValueError):
            self.import_data.read_file("file.txt")

    def test_xlsx_roundtrip_import(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl не установлен")
        fd, path = tempfile.mkstemp(suffix=".xlsx")
        os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        wb = Workbook(); ws = wb.active
        ws.append(["Фамилия", "Имя", "Отчество", "Курс", "Группа"])
        ws.append(["Кузнецов", "Артём", "Сергеевич", 2, "Д-500"])
        wb.save(path)
        res = self.import_data.import_file(path, dry_run=False)
        self.assertEqual(res["added"], 1)
        row = db.get_students("Кузнецов")[0]
        self.assertEqual(row["o_course"], 2)           # float 2.0 -> int 2


class TestExportColumnsAndFilters(DbTestCase):
    """Экспорт с пользовательским набором колонок и фильтрами (в т.ч. диапазоны)."""

    BASE = {"o_surname": "Иванов", "o_name": "Иван",
            "o_lastname": "Иванович", "o_course": "2", "o_group_name": "А-101"}

    def test_columns_whitelist_sanitizes(self):
        self.assertIsNone(db._export_columns(None))
        self.assertIsNone(db._export_columns(["evil", "id"]))
        got = db._export_columns(["o_name", "o_surname", "o_name", "evil", "id"])
        self.assertEqual(got, ["o_name", "o_surname"])   # порядок, без дублей/id

    def test_csv_custom_columns(self):
        db.add_student(dict(self.BASE, o_date_of_birth="2001-01-01"))
        fd, path = tempfile.mkstemp(suffix=".csv"); os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        n = db.export_students_csv(path, "", columns=["o_surname",
                                                      "o_date_of_birth"])
        self.assertEqual(n, 1)
        lines = open(path, encoding="utf-8-sig").read().strip().splitlines()
        self.assertEqual(lines[0], "Фамилия;Дата рождения")
        self.assertEqual(lines[1], "Иванов;2001-01-01")

    def test_pdf_custom_columns_and_title(self):
        db.add_student(dict(self.BASE))
        fd, path = tempfile.mkstemp(suffix=".pdf"); os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        n = db.export_students_pdf(path, "", title="Отчёт по курсу 2",
                                   filters={"o_course": "2"},
                                   columns=["o_surname", "o_course"])
        self.assertEqual(n, 1)
        with open(path, "rb") as f:
            self.assertEqual(f.read(5), b"%PDF-")

    def test_xlsx_custom_columns(self):
        try:
            from openpyxl import load_workbook
        except ImportError:
            self.skipTest("openpyxl не установлен")
        db.add_student(dict(self.BASE))
        fd, path = tempfile.mkstemp(suffix=".xlsx"); os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        db.export_students_xlsx(path, "", columns=["o_surname", "o_group_name"])
        wb = load_workbook(path)
        headers = [c.value for c in wb.active[1]]
        self.assertEqual(headers, ["Фамилия", "Группа"])

    def test_export_respects_range_filters(self):
        db.add_student(dict(self.BASE, o_date_of_birth="2000-05-05"))
        db.add_student(dict(self.BASE, o_surname="Ранний",
                            o_date_of_birth="1999-01-01"))
        fd, path = tempfile.mkstemp(suffix=".csv"); os.close(fd)
        self.addCleanup(lambda: os.path.exists(path) and os.remove(path))
        n = db.export_students_csv(
            path, "", filters={"o_date_of_birth_from": "2000-01-01"})
        self.assertEqual(n, 1)
        body = open(path, encoding="utf-8-sig").read()
        self.assertIn("Иванов", body)
        self.assertNotIn("Ранний", body)

if __name__ == "__main__":
    unittest.main()
