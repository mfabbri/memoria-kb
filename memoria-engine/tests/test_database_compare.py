"""Read-only answer to: what would be lost without this copy?"""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from caduti_fonti_report.document_analysis.database_safety import compare_databases


class DatabaseCompareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def database(self, name, records, results=(), extra=""):
        path = self.root / name
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE records (id TEXT PRIMARY KEY, value TEXT)")
            db.execute("CREATE TABLE results (id INTEGER PRIMARY KEY AUTOINCREMENT, query TEXT)")
            db.executemany("INSERT INTO records VALUES (?,?)", records)
            db.executemany("INSERT INTO results(query) VALUES (?)", [(q,) for q in results])
            if extra:
                db.executescript(extra)
        return path

    def test_older_subset_is_contained_and_nothing_is_written(self):
        main = self.database("main.sqlite", [("a", "1"), ("b", "2")], ["y", "x"])
        old = self.database("old.sqlite", [("a", "1")], ["x"])
        before = (main.read_bytes(), old.read_bytes())
        report = compare_databases(main, old)
        self.assertEqual(report["status"], "CONTAINED")
        self.assertEqual((main.read_bytes(), old.read_bytes()), before)

    def test_missing_changed_and_repeated_rows_are_reported(self):
        main = self.database("main.sqlite", [("a", "1")], ["x"])
        old = self.database("old.sqlite", [("a", "other"), ("c", "3")], ["x", "x"])
        report = compare_databases(main, old)
        self.assertEqual(report["status"], "NOT_CONTAINED")
        records = report["tables"]["records"]
        self.assertEqual((records["missing"], records["changed"], records["changed_columns"]), (1, 1, ["value"]))
        self.assertEqual(records["missing_examples"], ["c"])
        self.assertEqual(report["tables"]["results"]["missing"], 1)

    def test_table_only_in_the_copy_is_not_contained(self):
        main = self.database("main.sqlite", [])
        old = self.database("old.sqlite", [], extra="CREATE TABLE only (v TEXT); INSERT INTO only VALUES ('k');")
        self.assertEqual(compare_databases(main, old)["tables"]["only"]["missing"], 1)

    def test_plain_integer_keys_repeated_null_keys_and_value_types_count(self):
        schema = "CREATE TABLE pages (page INTEGER PRIMARY KEY, body TEXT); CREATE TABLE loose (v);"
        keys = "INSERT INTO records VALUES (NULL,'x');"
        main = self.database("main.sqlite", [], extra=schema + keys +
                             "INSERT INTO pages VALUES (1,'blank'); INSERT INTO loose VALUES (1);")
        old = self.database("old.sqlite", [], extra=schema + keys + keys +
                            "INSERT INTO pages VALUES (350,'blank'); INSERT INTO loose VALUES (1.0);")
        tables = compare_databases(main, old)["tables"]
        self.assertEqual([tables[n]["missing"] for n in ("pages", "records", "loose")], [1, 1, 1])

    def test_same_file_and_missing_file_are_refused(self):
        main = self.database("main.sqlite", [])
        for candidate in (main, self.root / "absent.sqlite"):
            with self.assertRaises(ValueError):
                compare_databases(main, candidate)
        self.assertFalse((self.root / "absent.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
