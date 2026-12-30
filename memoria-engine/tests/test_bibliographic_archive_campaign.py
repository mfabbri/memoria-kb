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
from urllib.parse import parse_qs, urlparse

import yaml

from caduti_fonti_report.document_analysis.bibliographic_archive_campaign import (
    archive_json,
    inspect_item,
    item_candidates,
    run_archive_campaign,
)

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class ArchiveCampaignTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        titles = ["Libro Uno", "Libro Uno", "Libro Due", "Libro Tre", "Libro Quattro"]
        editions = [{"edition_id": f"/books/OL{n}M", "title": title}
                    for n, title in enumerate(titles, 1)]
        self.source = self.root / "editions.json"
        self.source.write_text(json.dumps({"source_id": "open_library", "outcomes": [
            {"status": "completed", "editions": editions}]}), encoding="utf-8")
        self.config = {"authorized": True, "source_id": "internet_archive",
                       "edition_report_path": str(self.source),
                       "edition_ids": [e["edition_id"] for e in editions],
                       "max_search_requests": 4, "max_metadata_requests": 2}

    def test_registry_and_transport_allowlist(self):
        registry = yaml.safe_load((ROOT.parent / "memoria-sources/registry/camalanca_fonti.yaml").read_text(encoding="utf-8"))
        self.assertTrue(any(s["id"] == "internet_archive" for s in registry["sources"]))
        for folder, key in (("source_profiles", "search_profile"), ("source_strategies", "search_strategy"),
                            ("source_result_logic", "result_logic"), ("source_detail_logic", "detail_logic")):
            data = yaml.safe_load((ROOT.parent / "memoria-sources" / folder / "internet_archive.yaml").read_text(encoding="utf-8"))
            self.assertEqual(data[key]["source_id"], "internet_archive")
        with self.assertRaisesRegex(ValueError, "not allowed"):
            archive_json("https://evil.example/metadata/item")

    def test_six_call_campaign_cache_resume_and_conservative_file_leads(self):
        calls = []

        def fetch(url):
            calls.append(url)
            if "/advancedsearch.php?" in url:
                query = parse_qs(urlparse(url).query)["q"][0]
                title = query.split('"')[1]
                return {"response": {"numFound": 1, "docs": [{"identifier": "item" + str(len(calls)),
                                                "title": title, "mediatype": "texts"}]}}
            return {"metadata": {"title": "Libro", "mediatype": "texts"}, "files": [
                {"name": "book.pdf", "source": "original", "format": "Text PDF", "size": "123"},
                {"name": "book_thumb.jpg", "source": "original", "format": "JPEG"},
                {"name": "book_ocr.pdf", "source": "derivative", "format": "PDF"}]}

        run = self.root / "run"
        report = run_archive_campaign(self.config, run, fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 6)
        self.assertEqual(report["evaluation"]["titles_queried"], 4)
        self.assertTrue(all(o["provider_num_found"] == 1 for o in report["search_outcomes"]))
        self.assertEqual(report["evaluation"]["items_inspected"], 2)
        self.assertEqual(report["evaluation"]["distinct_file_leads"], 2)
        self.assertEqual(report["evaluation"]["full_text_verified_editions"], 0)
        lead = report["metadata_outcomes"][0]["item"]["file_leads"][0]
        self.assertEqual(lead["file_name"], "book.pdf")
        self.assertEqual(lead["download_permission"], "UNKNOWN")
        with closing(sqlite3.connect(run / "archive.sqlite")) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM calls").fetchone()[0], 6)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM cache").fetchone()[0], 6)
        run_archive_campaign(self.config, run, fetch=fetch, pause=lambda _: None)
        self.assertEqual(len(calls), 6)
        with self.assertRaisesRegex(ValueError, "Immutable"):
            run_archive_campaign({**self.config, "edition_ids": list(reversed(self.config["edition_ids"]))},
                                 run, fetch=fetch)

    def test_title_relation_and_file_manifest_fail_closed(self):
        rows = item_candidates("Libro Uno", {"response": {"docs": [
            {"identifier": "valid_1", "title": "LIBRO UNO"},
            {"identifier": "valid_2", "title": "Altro libro"}]}}, observed_at="now")
        self.assertEqual([r["title_relation"] for r in rows],
                         ["exact_normalized_candidate", "different_title_candidate"])
        self.assertTrue(all(r["reconciliation_status"] == "manual_required" for r in rows))
        with self.assertRaisesRegex(ValueError, "Missing item file manifest"):
            inspect_item("valid_1", {"metadata": {}}, observed_at="now")

    def test_failure_charged_without_retry_and_invalid_selection(self):
        with self.assertRaisesRegex(ValueError, "Invalid authorized"):
            run_archive_campaign({**self.config, "edition_ids": ["/books/OL9M"]}, self.root / "bad")
        report = run_archive_campaign(self.config, self.root / "failed",
                                      fetch=lambda _url: (_ for _ in ()).throw(TimeoutError("timeout")),
                                      pause=lambda _: None)
        self.assertEqual(report["metrics"]["requests"], 4)
        self.assertEqual(report["evaluation"]["searches_failed"], 4)

    def test_launcher_invalid_plan_offline(self):
        path = self.root / "config.json"
        path.write_text(json.dumps({**self.config, "edition_ids": ["/books/OL9M"]}), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "archive-campaign-run",
                                 "--input", str(path), "--run-dir", str(self.root / "cli")],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("campaign ledger", result.stderr)


if __name__ == "__main__":
    unittest.main()
