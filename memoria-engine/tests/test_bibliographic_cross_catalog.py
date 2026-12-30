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

import yaml

from caduti_fonti_report.document_analysis.bibliographic_cross_catalog import (
    evaluate_cross_catalog,
    google_books_json,
    query_for_edition,
    run_cross_catalog,
    volume_candidates,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class CrossCatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.edition = {"edition_id": "/books/OL1M", "record_url": "https://openlibrary.org/books/OL1M",
                        "title": "Libro", "isbn_candidates": ["9788869420023"]}
        self.title_edition = {"edition_id": "/books/OL2M", "record_url": "https://openlibrary.org/books/OL2M",
                              "title": "Altro libro", "isbn_candidates": []}
        report = {"source_id": "open_library", "outcomes": [{"status": "completed",
                  "editions": [self.edition, self.title_edition]}]}
        self.report_path = self.root / "editions.json"
        self.report_path.write_text(json.dumps(report), encoding="utf-8")
        self.config = {"authorized": True, "source_id": "google_books",
                       "edition_report_path": str(self.report_path),
                       "edition_ids": ["/books/OL1M", "/books/OL2M"], "max_requests": 2}

    def test_registry_and_query_selection(self):
        registry = yaml.safe_load((ROOT.parent / "memoria-sources/registry/camalanca_fonti.yaml").read_text(encoding="utf-8"))
        self.assertTrue(any(s["id"] == "google_books" for s in registry["sources"]))
        for folder, root_key in (("source_profiles", "search_profile"), ("source_strategies", "search_strategy"),
                                 ("source_result_logic", "result_logic"), ("source_detail_logic", "detail_logic")):
            data = yaml.safe_load((ROOT.parent / "memoria-sources" / folder / "google_books.yaml").read_text(encoding="utf-8"))
            self.assertEqual(data[root_key]["source_id"], "google_books")
        self.assertEqual(query_for_edition(self.edition), ("isbn:9788869420023", "isbn"))
        self.assertEqual(query_for_edition(self.title_edition), ('intitle:"Altro libro"', "title"))

    def test_match_and_availability_remain_candidacy(self):
        body = {"items": [{"id": "volume1", "volumeInfo": {"title": "Libro",
                 "industryIdentifiers": [{"type": "ISBN_13", "identifier": "9788869420023"}]},
                 "accessInfo": {"country": "IT", "viewability": "ALL_PAGES", "publicDomain": True,
                                "pdf": {"isAvailable": True}}},
                {"id": "volume2", "volumeInfo": {"title": "Different",
                 "industryIdentifiers": [{"identifier": "1111111111"}]},
                 "accessInfo": {"viewability": "PARTIAL"}}]}
        candidates = volume_candidates(self.edition, body, query="isbn:9788869420023",
                                       query_kind="isbn", observed_at="2026-11-29T00:00:00Z")
        self.assertEqual([c["relation"] for c in candidates], ["identifier_match", "identifier_mismatch"])
        self.assertEqual(candidates[0]["availability"], "provider_all_pages_unverified")
        self.assertFalse(candidates[0]["full_text_verified"])
        self.assertEqual(candidates[0]["download_permission"], "UNKNOWN")
        title = volume_candidates(self.title_edition, body, query='intitle:"Altro libro"',
                                  query_kind="title", observed_at="2026-11-29T00:00:00Z")
        self.assertEqual(title[0]["relation"], "manual_title_review")
        evaluation = evaluate_cross_catalog([{"status": "completed", "candidates": candidates},
                                             {"status": "completed", "candidates": candidates}])
        self.assertEqual(evaluation["distinct_volume_candidates"], 2)
        self.assertEqual(evaluation["candidate_links"], 2)
        self.assertEqual(evaluation["full_text_verified_editions"], 0)
        linked_twice = evaluate_cross_catalog([{"status": "completed", "candidates": [candidates[0]]},
                                               {"status": "completed", "candidates": [
                                                   {**candidates[0], "open_library_edition_id": "/books/OL2M"}]}])
        self.assertEqual((linked_twice["distinct_volume_candidates"], linked_twice["candidate_links"]), (1, 2))

    def test_runner_budget_cache_resume_and_immutable_config(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {"items": []}

        run = self.root / "run"
        report = run_cross_catalog(self.config, run, fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(report["evaluation"]["queries_completed"], 2)
        with closing(sqlite3.connect(run / "cross-catalog.sqlite")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM cache").fetchone()[0], 2)
        run_cross_catalog(self.config, run, fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 2)
        with self.assertRaisesRegex(ValueError, "Immutable"):
            run_cross_catalog({**self.config, "max_requests": 1}, run, fetch=fetch)

    def test_failed_attempt_charged_and_unselected_rejected(self):
        with self.assertRaisesRegex(ValueError, "Invalid authorized"):
            run_cross_catalog({**self.config, "edition_ids": ["/books/OL9M"]}, self.root / "bad")
        report = run_cross_catalog(self.config, self.root / "failed",
                                   fetch=lambda _url: (_ for _ in ()).throw(TimeoutError("timeout")),
                                   pause=lambda _: None)
        self.assertEqual(report["metrics"]["requests"], 2)
        self.assertEqual(report["evaluation"]["queries_failed"], 2)
        with self.assertRaisesRegex(ValueError, "not allowed"):
            google_books_json("https://evil.example/books/v1/volumes?q=a")

    def test_launcher_rejects_invalid_plan_offline(self):
        config = {**self.config, "edition_ids": ["/books/OL9M"]}
        path = self.root / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "cross-catalog-run",
                                 "--input", str(path), "--run-dir", str(self.root / "cli")],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("campaign ledger", result.stderr)


if __name__ == "__main__":
    unittest.main()
