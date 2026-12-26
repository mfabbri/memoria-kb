from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from caduti_fonti_report.document_analysis.database_safety import integrity_check, verified_backup


class DatabaseSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "evidence.sqlite"
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE source_document(id TEXT PRIMARY KEY, title TEXT NOT NULL)")
            db.execute("CREATE TABLE evidence(id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES source_document(id))")
            db.execute("INSERT INTO source_document VALUES ('s1', 'fixture')")
            db.execute("INSERT INTO evidence VALUES ('e1', 's1')")

    def tearDown(self):
        self.temp.cleanup()

    def test_integrity_pass_is_read_only(self):
        before = hashlib.sha256(self.database.read_bytes()).hexdigest()
        report = integrity_check(self.database)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["table_row_counts"], {"evidence": 1, "source_document": 1})
        self.assertEqual(hashlib.sha256(self.database.read_bytes()).hexdigest(), before)

    def test_integrity_detects_foreign_key_violation(self):
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("PRAGMA foreign_keys=OFF")
            db.execute("INSERT INTO evidence VALUES ('e2', 'missing')")
        report = integrity_check(self.database)
        self.assertEqual(report["status"], "NO-GO")
        self.assertTrue(report["foreign_key_errors"])

    def test_backup_is_verified_and_matches_source(self):
        destination = self.root / "backup" / "verified.sqlite"
        destination.parent.mkdir()
        report = verified_backup(self.database, destination, repository_root=self.root / "repository")
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["source_integrity"]["schema_sha256"], report["backup_integrity"]["schema_sha256"])
        self.assertEqual(report["source_integrity"]["table_row_counts"], report["backup_integrity"]["table_row_counts"])
        self.assertEqual(report["sha256"], hashlib.sha256(destination.read_bytes()).hexdigest())

    def test_backup_refuses_existing_destination_without_changing_it(self):
        destination = self.root / "already-there.sqlite"
        destination.write_bytes(b"keep")
        with self.assertRaisesRegex(ValueError, "already exists"):
            verified_backup(self.database, destination, repository_root=self.root / "repository")
        self.assertEqual(destination.read_bytes(), b"keep")

    def test_backup_refuses_repository_destination(self):
        repository = self.root / "repository"
        repository.mkdir()
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            verified_backup(self.database, repository / "backup.sqlite", repository_root=repository)

    def test_cli_integrity_emits_json(self):
        code_root = Path(__file__).resolve().parents[1] / "code"
        env = {**__import__("os").environ, "PYTHONPATH": str(code_root)}
        result = subprocess.run(
            [sys.executable, "-m", "caduti_fonti_report.memoria_cli", "database", "integrity",
             "--database", str(self.database)], capture_output=True, text=True, env=env, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "PASS")

    def test_cli_backup_emits_verified_receipt(self):
        code_root = Path(__file__).resolve().parents[1] / "code"
        env = {**__import__("os").environ, "PYTHONPATH": str(code_root)}
        destination = self.root / "cli-backup.sqlite"
        result = subprocess.run(
            [sys.executable, "-m", "caduti_fonti_report.memoria_cli", "database", "backup",
             "--database", str(self.database), "--destination", str(destination)],
            capture_output=True, text=True, env=env, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertTrue(destination.is_file())
        self.assertEqual(report["sha256"], hashlib.sha256(destination.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
