import os
import sys
import copy
import json
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from caduti_fonti_report.document_analysis.bibliographic_title_search import run_title_search

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


class TitleSearchTests(unittest.TestCase):
    def test_legacy_interrupted_retry_consumes_budget(self):
        config = {**self.config, "titles": ["Libro", "Altro"], "max_requests": 2, "max_429_retries": 1}
        run_title_search(config, self.root, fetch=lambda _: {"totalItems": 0}, pause=lambda _: None)
        with closing(sqlite3.connect(self.root / "title-search.sqlite")) as db:
            db.execute("DROP TABLE attempts")
            db.execute("DELETE FROM calls WHERE key=?", ("search:Altro",))
            db.execute("UPDATE calls SET outcome=NULL WHERE key=?", ("search:Libro",))
            db.commit()
        calls = []
        report = run_title_search(config, self.root, fetch=lambda url: calls.append(url), pause=lambda _: None)
        self.assertEqual(calls, [])
        self.assertEqual(report["metrics"]["transport_attempts"], 2)
        self.assertEqual(report["search_outcomes"][1]["status"], "budget_exhausted")

    def test_retry_cannot_exceed_persisted_budget(self):
        def fake_google(url, *, reserve_attempt, **kwargs):
            reserve_attempt()
            reserve_attempt()
            self.fail("Retry should be blocked before dispatch")

        with patch("caduti_fonti_report.document_analysis.bibliographic_title_search.google_books_json",
                   side_effect=fake_google):
            report = run_title_search({**self.config, "max_429_retries": 1}, self.root, pause=lambda _: None)
        self.assertEqual(report["metrics"]["transport_attempts"], 1)
        self.assertEqual(report["search_outcomes"][0]["status"], "failed")

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = {"authorized": True, "source_id": "google_books", "titles": ["Libro"],
                       "max_requests": 1}

    def test_google_title_and_retry_without_open_library(self):
        body = {"totalItems": 1, "items": [{"id": "fixture1", "volumeInfo": {"title": "Libro"},
                "accessInfo": {"viewability": "ALL_PAGES", "publicDomain": True}}]}
        calls = []

        def fetch(url):
            calls.append(url)
            return body

        report = run_title_search(self.config, self.root, fetch=fetch)
        self.assertIn("intitle", calls[0])
        candidate = report["search_outcomes"][0]["candidates"][0]
        self.assertEqual(candidate["requested_title"], "Libro")
        self.assertNotIn("open_library_edition_id", candidate)
        self.assertFalse(candidate["full_text_verified"])
        self.assertFalse(report["claim_eligible"])
        raw = (self.root / "title-search-report.json").read_bytes()
        self.assertEqual(run_title_search(self.config, self.root, fetch=fetch), report)
        self.assertEqual(len(calls), 1)
        self.assertEqual(raw, (self.root / "title-search-report.json").read_bytes())

    def test_completed_zero_results_is_not_a_transport_failure(self):
        report = run_title_search(self.config, self.root / "no-results", fetch=lambda _: {"totalItems": 0})
        outcome = report["search_outcomes"][0]
        self.assertEqual(outcome["status"], "completed")
        self.assertEqual(outcome["outcome_classification"], "no_results")
        self.assertNotIn("failure_class", outcome)
        self.assertEqual(report["metrics"]["transport_attempts"], 1)

    def test_archive_single_title_metadata_and_budget(self):
        config = {**self.config, "source_id": "internet_archive", "max_requests": 2,
                  "max_metadata_requests": 1}
        calls = []

        def fetch(url):
            calls.append(url)
            if "/metadata/" in url:
                return {"metadata": {"title": "Libro"}, "files": [
                    {"name": "book.pdf", "source": "original", "size": "20"}]}
            return {"response": {"numFound": 1, "docs": [
                {"identifier": "fixture-item", "title": "Libro"}]}}

        report = run_title_search(config, self.root / "full", fetch=fetch)
        self.assertEqual(len(calls), 2)
        self.assertEqual(report["metadata_outcomes"][0]["item"]["file_leads"][0]["file_name"], "book.pdf")
        limited = {**config, "max_requests": 1}
        report = run_title_search(limited, self.root / "limited", fetch=fetch)
        self.assertEqual(report["metrics"]["requests"], 1)
        self.assertEqual(report["metadata_outcomes"][0]["status"], "budget_exhausted")
        self.assertEqual(len(calls), 3)

    def test_transport_failure_and_interruption_never_dispatch_again(self):
        with patch("builtins.print"):
            for error in (OSError("fixture failure"), KeyboardInterrupt()):
                directory = self.root / type(error).__name__
                calls = []

                def fetch(url, error=error, calls=calls):
                    calls.append(url)
                    raise error

                if isinstance(error, KeyboardInterrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        run_title_search(self.config, directory, fetch=fetch)
                else:
                    first = run_title_search(self.config, directory, fetch=fetch)
                    self.assertEqual(first["search_outcomes"][0]["status"], "failed")
                report = run_title_search(self.config, directory, fetch=fetch)
                self.assertEqual(report["metrics"]["requests"], 1)
                self.assertEqual(len(calls), 1)

    def test_invalid_plans_fail_before_network_and_changed_plan_is_rejected(self):
        invalid = [{"authorized": False}, {"titles": ["Libro", "Libro"]}, {"titles": ["Libro\n"]},
                   {"max_requests": True}, {"max_metadata_requests": 1}, {"titles": []},
                   {"titles": ['Bad " title']}, {"source_id": "unknown"}]
        for index, changes in enumerate(invalid):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    run_title_search({**self.config, **changes}, self.root / str(index),
                                     fetch=lambda _: self.fail("Unexpected dispatch"))
        run_title_search(self.config, self.root / "valid", fetch=lambda _: {"totalItems": 0})
        changed = copy.deepcopy(self.config)
        changed["titles"] = ["Other"]
        with self.assertRaisesRegex(ValueError, "Immutable"):
            run_title_search(changed, self.root / "valid", fetch=lambda _: self.fail("Unexpected dispatch"))

    def test_exclusive_run_lock_prevents_concurrent_dispatch(self):
        (self.root / ".title-search.lock").write_text("fixture")
        with self.assertRaisesRegex(ValueError, "running or interrupted"):
            run_title_search(self.config, self.root, fetch=lambda _: self.fail("Unexpected dispatch"))

    def test_rate_limit_stops_remaining_titles_and_resume(self):
        config = {**self.config, "titles": ["Libro", "Other"], "max_requests": 2}
        calls = []

        def fetch(url):
            calls.append(url)
            raise HTTPError(url, 429, "Rate limited", {}, None)

        for _attempt in range(2):
            report = run_title_search(config, self.root, fetch=fetch)
            self.assertEqual(report["status"], "incomplete")
            self.assertEqual(report["metrics"]["requests"], 1)
            self.assertEqual(report["search_outcomes"][0]["failure_class"], "http_429")
            self.assertEqual(report["search_outcomes"][0]["error_phase"], "http_response")
            self.assertNotIn("outcome_classification", report["search_outcomes"][0])
            self.assertEqual(len(report["search_outcomes"]), 1)
        self.assertEqual(len(calls), 1)
        path = self.root / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "google-books-search", "--input", str(path),
                                 "--run-dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(json.loads(result.stdout)["metrics"]["requests"], 1)

    def test_cached_response_tampering_blocks_resume_without_dispatch(self):
        run_title_search(self.config, self.root, fetch=lambda _: {"totalItems": 0})
        with closing(sqlite3.connect(self.root / "title-search.sqlite")) as db:
            db.execute("UPDATE cache SET body=?", ('{"totalItems":1}',))
            db.commit()
        with self.assertRaisesRegex(ValueError, "Cached response"):
            run_title_search(self.config, self.root, fetch=lambda _: self.fail("Unexpected dispatch"))

    def test_archive_429_stops_all_dispatches_including_metadata_on_resume(self):
        config = {**self.config, "source_id": "internet_archive", "titles": ["Libro", "Other"],
                  "max_requests": 4, "max_metadata_requests": 2}
        for stage in ("search", "metadata"):
            with self.subTest(stage=stage):
                calls = []

                def fetch(url, stage=stage, calls=calls):
                    calls.append(url)
                    if (stage == "search" and len(calls) == 2) or "/metadata/" in url:
                        raise HTTPError(url, 429, "Rate limited", {}, None)
                    title = "Libro" if len(calls) == 1 else "Other"
                    return {"response": {"numFound": 1, "docs": [
                        {"identifier": title.lower(), "title": title}]}}

                directory = self.root / stage
                first = run_title_search(config, directory, fetch=fetch, pause=lambda _: None)
                self.assertEqual(first["status"], "incomplete")
                self.assertEqual(len(calls), 2 if stage == "search" else 3)
                self.assertEqual(len(first["metadata_outcomes"]), 0 if stage == "search" else 1)
                self.assertEqual(run_title_search(config, directory, fetch=fetch), first)
                self.assertEqual(len(calls), 2 if stage == "search" else 3)

    def test_launcher_routes_both_commands_offline_on_resume(self):
        for command, source, body in (
            ("google-books-search", "google_books", {"totalItems": 0}),
            ("archive-title-search", "internet_archive", {"response": {"numFound": 0, "docs": []}}),
        ):
            config = {**self.config, "source_id": source}
            directory = self.root / source
            run_title_search(config, directory, fetch=lambda _, body=body: body)
            path = self.root / (source + ".json")
            path.write_text(json.dumps(config), encoding="utf-8")
            result = subprocess.run([str(LAUNCHER), "bibliography", command, "--input", str(path),
                                     "--run-dir", str(directory)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["metrics"]["requests"], 1)
            wrong = "archive-title-search" if source == "google_books" else "google-books-search"
            result = subprocess.run([str(LAUNCHER), "bibliography", wrong, "--input", str(path),
                                     "--run-dir", str(directory)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
