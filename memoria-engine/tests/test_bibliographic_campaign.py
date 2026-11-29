from __future__ import annotations

import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError

from caduti_fonti_report.document_analysis.bibliographic_campaign import run_campaign
from caduti_fonti_report.document_analysis.bibliographic_discovery import (
    ACCESS,
    TEXT,
    assess_asset,
    open_library_metadata,
    open_library_search,
    probe_asset,
)

ROOT = Path(__file__).resolve().parents[1]


class CampaignTests(unittest.TestCase):
    def test_metadata_and_repeated_page(self):
        key = "/books/OL123M"
        resolved = open_library_metadata(key, lambda _: {"key": key, "title": "Test"})
        self.assertFalse(resolved["claim_eligible"])
        with self.assertRaises(ValueError):
            open_library_metadata(key, lambda _: {"key": "/books/OL9M", "title": "Wrong"})
        with self.assertRaises(ValueError):
            open_library_search("x", lambda *_: {"docs": [{"key": "/works/OL1W", "title": "same"}]}, page_size=1)
        for access in ACCESS:
            for text in TEXT:
                self.assertEqual(assess_asset({"asset_id": "x", "access_status": access,
                                              "text_status": text})["verification_status"], "UNVERIFIED")

    def test_probe_format_and_redirect_guards(self):
        budget = {"used": 0, "limit": 3}
        url = "https://example.org/book.pdf"
        response = {"status_code": 200, "final_url": url, "content_type": "application/pdf", "prefix": b"%PDF-1.7"}
        result = probe_asset(url, lambda _: response, allowed_hosts={"example.org"}, budget=budget)
        self.assertTrue(result["reachable_document"])
        self.assertFalse(result["full_text_verified"])
        self.assertFalse(probe_asset(url, lambda _: {**response, "prefix": b"<html>"},
                                     allowed_hosts={"example.org"}, budget=budget)["reachable_document"])
        with self.assertRaises(ValueError):
            probe_asset(url, lambda _: {**response, "final_url": "https://blocked.example/file"},
                        allowed_hosts={"example.org"}, budget=budget)

    def test_two_workers_share_request_limit(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as folder:
            config = {"authorized": True, "source_id": "open_library", "queries": ["x"], "max_requests": 1}
            def worker():
                return run_campaign(config, Path(folder), fetch=lambda _: {"docs": []}, pause=lambda _: None)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: worker(), range(2)))
            self.assertTrue(all(r["metrics"]["requests"] <= 1 for r in results))

    def test_cache_retry_resume_and_global_budget(self):
        calls = []

        def fetch(url):
            calls.append(url)
            if len(calls) == 1:
                raise HTTPError(url, 429, "rate", {"Retry-After": "0"}, None)
            return {"docs": [{"key": "/works/OL1W", "title": "Resistenza"}]}

        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as folder:
            root = Path(folder)
            config = {"authorized": True, "source_id": "open_library", "queries": ["Romagna"], "max_requests": 2}
            report = run_campaign(config, root, fetch=fetch, pause=lambda _: None)
            self.assertEqual(report["metrics"]["requests"], 2)
            self.assertEqual(report["metrics"]["unique_records"], 1)
            self.assertEqual(run_campaign(config, root, fetch=fetch)["metrics"]["requests"], 2)
            self.assertEqual(len(calls), 2)
            with closing(sqlite3.connect(root / "discovery.sqlite")) as db:
                db.execute("DELETE FROM outcomes")
                db.commit()
            cached = run_campaign(config, root, fetch=fetch)
            self.assertEqual(cached["metrics"]["cache_hits_this_session"], 1)
            self.assertEqual(len(calls), 2)
            with self.assertRaises(ValueError):
                run_campaign({**config, "max_requests": 3}, root, fetch=fetch)

    def test_budget_exhaustion_and_authorization(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as folder:
            config = {"authorized": True, "source_id": "open_library", "queries": ["one", "two"], "max_requests": 1}
            report = run_campaign(config, Path(folder), fetch=lambda _: {"docs": []}, pause=lambda _: None)
            self.assertEqual(report["metrics"]["requests"], 1)
            self.assertEqual(sum(o["status"] == "failed" for o in report["outcomes"]), 1)
            with self.assertRaises(ValueError):
                run_campaign({**config, "authorized": False}, Path(folder))
