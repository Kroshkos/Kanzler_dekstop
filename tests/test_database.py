"""Тесты слоя БД приложения «Канцлер» (без Flet).

Запуск:  python -m unittest discover tests  (из корня проекта)
"""

import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database as db          # noqa: E402
import db_schema               # noqa: E402


class DbTestCase(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        db.DB_PATH = self.path
        # изоляция резервных копий: временный BASE_DIR (бэкапы кладутся в
        # <BASE_DIR>/backups), чтобы тесты не создавали файлы в репозитории
        self._orig_base_dir = db.BASE_DIR
        db.BASE_DIR = tempfile.mkdtemp(prefix="kanzler_base_")
        db.init_db()

    def tearDown(self):
        import shutil
        shutil.rmtree(db.BASE_DIR, ignore_errors=True)
        db.BASE_DIR = self._orig_base_dir
        if os.path.exists(self.path):
            os.unlink(self.path)


class TestStudents(DbTestCase):
    BASE = {"o_surname": "Иванов", "o_name": "Иван", "o_lastname": "Иванович",
            "o_course": "2", "o_group_name": "А-101"}

    def test_add_and_get(self):
        sid = db.add_student(dict(self.BASE, o_age="19"))
        row = db.get_student(sid)
        self.assertEqual(row["o_surname"], "Иванов")
        self.assertEqual(row["o_age"], 19)   # приведение к int

    def test_validation_required(self):
        with self.assertRaises(ValueError):
            db.add_student({"o_surname": "Петров"})

    def test_validation_course_range(self):
        errors = db.validate_student_data(dict(self.BASE, o_course="9"))
        self.assertTrue(any("Курс" in e for e in errors))

    def test_update_and_delete(self):
        sid = db.add_student(dict(self.BASE))
        self.assertEqual(db.update_student(sid, {"o_group_name": "Б-202"}), 1)
        self.assertEqual(db.get_student(sid)["o_group_name"], "Б-202")
        self.assertEqual(db.delete_student(sid), 1)
        self.assertIsNone(db.get_student(sid))

    def test_update_cannot_clear_required_field(self):
        """Очистка обязательного поля при редактировании — ValueError,
        а не сырой sqlite3.IntegrityError."""
        sid = db.add_student(dict(self.BASE))
        with self.assertRaises(ValueError):
            db.update_student(sid, {"o_surname": ""})
        # данные не изменились
        self.assertEqual(db.get_student(sid)["o_surname"], "Иванов")
        db.delete_student(sid)

    def test_validation_phone_format(self):
        ok = db.validate_student_data(dict(self.BASE, kontact_number="+7 (999) 123-45-67"))
        self.assertEqual(ok, [])
        bad = db.validate_student_data(dict(self.BASE, kontact_number="abc+7(999) junk"))
        self.assertTrue(any("телефон" in e.lower() for e in bad))

    def test_search_case_insensitive_cyrillic_and_latin(self):
        db.add_student(dict(self.BASE))
        db.add_student(dict(self.BASE, o_surname="Petrov", o_name="Petr",
                            o_lastname="Petrovich"))
        self.assertEqual(len(db.get_students("иван")), 1)
        self.assertEqual(len(db.get_students("ИВАНОВ")), 1)
        self.assertEqual(len(db.get_students("petr")), 1)      # латиница
        self.assertEqual(len(db.get_students("PETR")), 1)
        self.assertEqual(db.count_students("А-101"), 2)  # обе группы А-101

    def test_pagination(self):
        for i in range(30):
            db.add_student(dict(self.BASE, o_surname=f"Фамилия{i:02d}"))
        page1 = db.get_students(limit=25, offset=0)
        page2 = db.get_students(limit=25, offset=25)
        self.assertEqual(len(page1), 25)
        self.assertEqual(len(page2), 5)
        self.assertEqual(db.count_students(), 30)
        ids = {r["id"] for r in page1} | {r["id"] for r in page2}
        self.assertEqual(len(ids), 30)

    def test_export_csv(self):
        db.add_student(dict(self.BASE, kontact_email="a@b.ru"))
        fd, path = tempfile.mkstemp(suffix=".csv")
        os.close(fd)
        try:
            n = db.export_students_csv(path)
            self.assertEqual(n, 1)
            with open(path, encoding="utf-8-sig") as f:
                lines = f.read().splitlines()
            self.assertIn("Фамилия", lines[0])
            self.assertIn("Иванов", lines[1])
        finally:
            os.unlink(path)


class TestUsers(DbTestCase):
    def test_default_admin(self):
        self.assertTrue(db.check_user("admin", "admin"))
        self.assertFalse(db.check_user("admin", "wrong"))

    def test_create_and_change_password(self):
        self.assertTrue(db.create_user("test", "secret1"))
        self.assertFalse(db.create_user("test", "other"))     # дубликат
        self.assertTrue(db.check_user("test", "secret1"))
        self.assertTrue(db.change_password("test", "secret1", "newpass"))
        self.assertFalse(db.check_user("test", "secret1"))
        self.assertTrue(db.check_user("test", "newpass"))
        self.assertFalse(db.change_password("test", "bad-old", "x1234"))

    def test_legacy_hash_format_still_works(self):
        """Старый формат '<salt>$<digest>' (100k итераций) остаётся валидным."""
        import hashlib
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", b"oldpass", salt, 100_000)
        stored = salt.hex() + "$" + digest.hex()
        with db.connect_to_db() as conn:
            conn.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                         ("legacy", stored))
            conn.commit()
        self.assertTrue(db.check_user("legacy", "oldpass"))
        self.assertFalse(db.check_user("legacy", "nope"))


class TestMigration(unittest.TestCase):
    """Не наследуется от DbTestCase: эти тесты работают с собственными
    временными БД (или legacy-схемой), а не со стандартной."""

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self._saved_path = db.DB_PATH
        db.DB_PATH = self.path

    def tearDown(self):
        db.DB_PATH = self._saved_path
        if os.path.exists(self.path):
            os.unlink(self.path)

    def _make_legacy(self, rows=True):
        conn = sqlite3.connect(":memory:")
        cols = ["id INTEGER PRIMARY KEY", "o_surname TEXT NOT NULL",
                "o_name TEXT NOT NULL", "o_bad TEXT", "if_family TEXT",
                "ld_pvk_additional TEXT"]
        conn.execute("CREATE TABLE students (%s)" % ", ".join(cols))
        if rows:
            # строки без обязательных o_lastname/o_course/o_group_name
            conn.execute("INSERT INTO students (o_surname, o_name) "
                         "VALUES ('Сидоров', 'Сидор')")
        return conn

    def test_migrate_with_rows_no_crash(self):
        """Раньше падало: Cannot add a NOT NULL column with default value NULL."""
        conn = self._make_legacy(rows=True)
        actions = db_schema.migrate_db(conn)
        self.assertIn("renamed o_bad -> o_bad_habits", actions)
        cols = db_schema.table_columns(conn, "students")
        for c in db_schema.STUDENT_COLUMNS:
            self.assertIn(c, cols)
        row = conn.execute("SELECT o_surname, o_lastname FROM students").fetchone()
        self.assertEqual(row[0], "Сидоров")

    def test_migrate_empty(self):
        conn = self._make_legacy(rows=False)
        db_schema.migrate_db(conn)
        self.assertEqual(set(db_schema.STUDENT_COLUMNS),
                         set(db_schema.table_columns(conn, "students")))

    def test_users_password_migration(self):
        """Legacy-БД: таблица users с открытым паролем, таблицы students нет.

        init_db() должен переименовать password -> password_hash и захешить
        существующие пароли; admin по умолчанию не создаётся (users не пуста).
        """
        conn = sqlite3.connect(self.path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, "
                     "username TEXT UNIQUE, password TEXT)")
        conn.execute("INSERT INTO users (username, password) VALUES ('u1', 'p1')")
        conn.commit()
        conn.close()

        db.init_db()

        c = db.connect_to_db()
        cols = [r[1] for r in c.execute("PRAGMA table_info(users)")]
        self.assertIn("password_hash", cols)
        self.assertNotIn("password", cols)
        h = c.execute(
            "SELECT password_hash FROM users WHERE username='u1'").fetchone()[0]
        self.assertTrue(h.startswith("pbkdf2_sha256$"))
        self.assertTrue(db._verify_password("p1", h))
        self.assertTrue(db.check_user("u1", "p1"))       # старый пароль работает
        self.assertFalse(db.check_user("u1", "wrong"))
        # Таблица students создана миграцией
        tables = [r[0] for r in c.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")]
        self.assertIn("students", tables)


if __name__ == "__main__":
    unittest.main()
