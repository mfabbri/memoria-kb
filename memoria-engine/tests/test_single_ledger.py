"""A workspace keeps one research ledger."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from caduti_fonti_report.document_analysis import research_state
from caduti_fonti_report.document_analysis.bibliographic_discovery import campaign_checkpoint

CONFIG = {"offline_fixture": True, "max_requests": 1}


class SingleLedgerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "workspace"
        self.root.mkdir()
        self.bound = self.root / "ledger.sqlite"
        research_state.initialize(self.bound, create=True)
        research_state.register_workspace(self.bound, provider="local", workspace_ref=str(self.root),
                                          binding={"research_state_database": str(self.bound)})
        self.other = self.root / "runs" / "new" / "campaign-ledger.sqlite"

    def campaign(self, path):
        return campaign_checkpoint(path, "c", CONFIG, "a", max_attempts=1)

    def test_new_ledger_in_the_workspace_is_refused_without_traces(self):
        for create in (self.campaign, lambda p: research_state.initialize(p, create=True)):
            with self.assertRaisesRegex(ValueError, "already has a research ledger"):
                create(self.other)
        self.assertFalse((self.root / "runs").exists())

    def test_bound_ledger_accepts_new_campaigns(self):
        self.assertEqual(self.campaign(self.bound)["status"], "reserved")

    def test_existing_ledger_and_outside_paths_still_work(self):
        outside = self.base / "outside.sqlite"
        self.assertEqual(self.campaign(outside)["status"], "reserved")
        old = self.root / "old.sqlite"
        old.write_bytes(outside.read_bytes())
        self.assertEqual(self.campaign(old)["status"], "reserved")

    def test_existing_file_that_is_not_a_ledger_is_not_turned_into_one(self):
        empty, cache = self.root / "empty.sqlite", self.root / "cache.sqlite"
        empty.write_bytes(b"")
        with closing(sqlite3.connect(cache)) as db, db:
            db.execute("CREATE TABLE cache (k TEXT)")
        for path in (empty, cache):
            before = path.read_bytes()
            for create in (self.campaign, research_state.initialize):
                with self.assertRaisesRegex(ValueError, "already has a research ledger"):
                    create(path)
            self.assertEqual(path.read_bytes(), before)

    def test_unverifiable_binding_refuses_creation(self):
        (self.root / ".memoria-workspace-binding.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.campaign(self.other)
        self.assertFalse(self.other.exists())


if __name__ == "__main__":
    unittest.main()
