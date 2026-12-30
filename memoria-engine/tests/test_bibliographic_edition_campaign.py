from __future__ import annotations

import os
import sys
import json
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_edition_campaign import (
    evaluate_followup,
    fetch_editions,
    run_edition_campaign,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class EditionCampaignTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.pilot = {"source_id": "open_library", "config_sha256": "pilot",
                      "outcomes": [{"status": "completed", "records": [
                          {"source_id": "open_library", "source_record_id": "/works/OL1W"},
                          {"source_id": "open_library", "source_record_id": "/works/OL2W"}]}]}
        self.pilot_path = self.root / "pilot.json"
        self.pilot_path.write_text(json.dumps(self.pilot), encoding="utf-8")
        self.config = {"authorized": True, "source_id": "open_library",
                       "pilot_report_path": str(self.pilot_path),
                       "work_ids": ["/works/OL1W", "/works/OL2W"],
                       "max_requests": 2, "edition_limit": 10}

    def test_bounded_resolution_assets_resume_and_evaluation(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {"size": 1, "entries": [{"key": "/books/OL3M", "title": "Libro",
                                            "ocaid": "item_1", "ia": ["item_1"], "isbn_13": ["123"]}]}

        report = run_edition_campaign(self.config, self.root / "run", fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(report["metrics"]["requests"], 2)
        self.assertEqual(report["evaluation"]["distinct_edition_candidates"], 1)
        self.assertEqual(report["evaluation"]["full_text_verified_editions"], 0)
        edition = report["outcomes"][0]["editions"][0]
        self.assertEqual(edition["asset_candidates"][0]["record_url"], "https://archive.org/details/item_1")
        self.assertEqual(edition["stop_reason"], "rights_and_complete_asset_not_verified")
        self.assertFalse(edition["claim_eligible"])
        with closing(sqlite3.connect(self.root / "run" / "editions.sqlite")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM cache").fetchone()[0], 2)
        again = run_edition_campaign(self.config, self.root / "run", fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(again["metrics"]["requests"], 2)
        changed = {**self.config, "edition_limit": 11}
        with self.assertRaisesRegex(ValueError, "Immutable"):
            run_edition_campaign(changed, self.root / "run", fetch=fetch, pause=lambda _: None)

    def test_failed_attempt_charged_and_no_automatic_retry(self):
        def fetch(_url):
            raise TimeoutError("provider timeout")

        report = run_edition_campaign(self.config, self.root / "run", fetch=fetch, pause=lambda _: None)
        self.assertEqual(report["metrics"]["requests"], 2)
        self.assertEqual(report["evaluation"]["works_failed"], 2)
        self.assertTrue(all(o["status"] == "failed" for o in report["outcomes"]))

    def test_rejects_unselected_work_and_endpoint(self):
        with self.assertRaisesRegex(ValueError, "Invalid authorized"):
            run_edition_campaign({**self.config, "work_ids": ["/works/OL9W"]}, self.root / "bad")
        with self.assertRaisesRegex(ValueError, "not allowed"):
            fetch_editions("https://evil.example/works/OL1W/editions.json?limit=10")

    def test_no_metadata_promotion_even_with_borrow_or_preview(self):
        outcome = {"status": "completed", "editions": [{"edition_id": "/books/OL3M",
                   "material_type": "monograph", "material_type_evidence": "catalogue record",
                   "full_text_verified": False, "asset_candidates": [],
                   "access_status": "borrowable", "rights_verified": False}]}
        result = evaluate_followup(self.pilot, [outcome, outcome])
        self.assertEqual(result["distinct_edition_candidates"], 1)
        self.assertEqual(result["distinct_monograph_editions"], 1)
        self.assertEqual(result["full_text_verified_editions"], 0)

    def test_launcher_offline_fixture(self):
        config_path = self.root / "config.json"
        config_path.write_text(json.dumps(self.config), encoding="utf-8")
        # Missing work IDs are rejected before any network call.
        invalid = {**self.config, "work_ids": ["/works/OL9W"]}
        config_path.write_text(json.dumps(invalid), encoding="utf-8")
        completed = subprocess.run([str(LAUNCHER), "bibliography", "edition-campaign-run",
                                    "--input", str(config_path), "--run-dir", str(self.root / "cli")],
                                   capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("campaign ledger", completed.stderr)


if __name__ == "__main__":
    unittest.main()
