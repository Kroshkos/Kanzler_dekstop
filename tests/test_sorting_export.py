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


if __name__ == "__main__":
    unittest.main()
