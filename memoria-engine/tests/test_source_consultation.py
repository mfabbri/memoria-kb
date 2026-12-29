import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from caduti_fonti_report.connectors.storia_memoria_bo_executor import fetch_storia_memoria_bo_detail_html
from caduti_fonti_report.source_consultation import _curl, _pdf_details, _policies, run_consultation, validate_plan

POLICIES = {"fixture": {"url_prefixes": ["https://example.test/"], "browser_fallback": True,
                        "min_interval_seconds": 1}}


def plan(*paths, budget=4, browser=True):
    return {"authorization": "offline-fixture", "max_requests": budget, "allow_browser": browser,
            "items": [{"source_id": "fixture", "url": "https://example.test/" + p} for p in paths]}


class ConsultationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.ledger = Path(self.directory.name) / "ledger.json"

    def run_plan(self, value, **kwargs):
        return run_consultation(value, self.ledger, policies=POLICIES, sleep=lambda _: None, **kwargs)

    def test_primary_failure_fallback_success_and_shared_ledger(self):
        http = Mock(side_effect=URLError("offline"))
        browser = Mock(return_value="document")
        value = plan("a", budget=2)
        value["items"][0]["primary"] = "tool_error"
        result = self.run_plan(value, http=http, browser=browser)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["results"][0]["channel"], "browser")
        http.assert_called_once_with("https://example.test/a")
        browser.assert_called_once_with("https://example.test/a")
        ledger = json.loads(self.ledger.read_text())
        self.assertEqual([a["channel"] for a in ledger["attempts"]], ["http", "browser"])
        self.assertEqual(ledger["attempts"][0]["failure_class"], "network_error")
        self.assertNotIn("content", ledger["attempts"][1])
        self.assertEqual(self.run_plan(value, http=http, browser=browser)["results"][0]["status"], "already_attempted")
        self.assertEqual(http.call_count, 1)

    def test_http_denials_and_rate_limit_stop_source(self):
        for status in (401, 403, 429):
            with self.subTest(status=status):
                ledger = self.ledger.with_name(str(status) + ".json")
                http = Mock(side_effect=HTTPError("https://example.test/a", status, "stop", {}, io.BytesIO()))
                browser = Mock()
                result = run_consultation(plan("a", "b"), ledger, policies=POLICIES, http=http, browser=browser)
                self.assertEqual(result["results"][0]["diagnostic"]["http_status"], status)
                self.assertEqual(result["results"][1]["status"], "stopped")
                http.assert_called_once()
                browser.assert_not_called()

    def test_budget_and_partial_success(self):
        http = Mock(side_effect=["first", URLError("offline")])
        browser = Mock()
        result = self.run_plan(plan("a", "b", "c", budget=2), http=http, browser=browser)
        self.assertEqual(result["status"], "partial")
        self.assertEqual([r["status"] for r in result["results"]], ["success", "budget_exhausted", "budget_exhausted"])
        self.assertEqual(result["requests_used"], 2)
        browser.assert_not_called()

    def test_host_stop_and_browser_permission(self):
        value = plan("a", browser=False)
        value["items"][0]["primary"] = "denied"
        http, browser = Mock(), Mock()
        self.assertEqual(self.run_plan(value, http=http, browser=browser)["status"], "no_success")
        http.assert_not_called()
        value = plan("a", browser=False)
        result = self.run_plan(value, http=Mock(side_effect=URLError("offline")), browser=browser)
        self.assertEqual(result["status"], "no_success")
        browser.assert_not_called()

    def test_scope_and_immutable_plan(self):
        value = plan("a")
        self.run_plan(value, http=Mock(return_value="ok"))
        with self.assertRaises(ValueError):
            self.run_plan(plan("b"), http=Mock())
        value["items"][0]["url"] = "https://other.test/a"
        with self.assertRaises(ValueError):
            validate_plan(value, POLICIES)
        self.assertEqual(set(_policies()) - {"german_docs_in_russia_wwii"},
                         {"ci_portano_via", "wikisource_it", "storia_memoria_bo", "istituto_parri", "cidra"})

    def test_exact_pdf_and_explicit_curl_policy(self):
        policies = {"fixture": {"exact_urls": ["https://example.test/a.pdf"], "curl_transport": True}}
        value = plan("a.pdf", browser=False)
        value["items"][0]["transport"] = "curl"
        validate_plan(value, policies)
        for url in ("https://example.test/a.pdf?x=1", "https://example.test/a.pdf/other"):
            value["items"][0]["url"] = url
            with self.assertRaises(ValueError):
                validate_plan(value, policies)
        value["items"][0]["url"] = "https://example.test/a.pdf"
        policies["fixture"]["curl_transport"] = False
        with self.assertRaises(ValueError):
            validate_plan(value, policies)

    def test_curl_is_explicit_and_uses_shared_ledger(self):
        policies = {"fixture": {"url_prefixes": ["https://example.test/"], "curl_transport": True}}
        value = plan("a", browser=False, budget=1)
        value["items"][0]["transport"] = "curl"
        http, browser = Mock(), Mock()
        with patch("caduti_fonti_report.source_consultation._curl", return_value="text") as curl:
            result = run_consultation(value, self.ledger, policies=policies, http=http, browser=browser)
        self.assertEqual(result["requests_used"], 1)
        self.assertEqual(json.loads(self.ledger.read_text())["attempts"][0]["channel"], "curl")
        curl.assert_called_once_with("https://example.test/a")
        http.assert_not_called()
        browser.assert_not_called()

    def test_curl_command_and_http_stop(self):
        def fake_run(command, **_kwargs):
            self.assertEqual(command[:2], ["curl.exe", "-q"])
            self.assertNotIn("--location", command)
            self.assertNotIn("--insecure", command)
            self.assertIn("--max-filesize", command)
            target = Path(command[command.index("--output") + 1])
            target.write_bytes(b"hello")
            return subprocess.CompletedProcess(command, 0, stdout=b"403", stderr=b"")

        with patch("caduti_fonti_report.source_consultation.subprocess.run", side_effect=fake_run):
            with self.assertRaises(HTTPError) as caught:
                _curl("https://example.test/a")
        self.assertEqual(caught.exception.code, 403)

    def test_pdf_metadata_and_page_binding(self):
        from pypdf import PdfWriter

        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.add_metadata({"/Title": "Fixture", "/Author": "Author"})
        raw = io.BytesIO()
        writer.write(raw)
        content, info = _pdf_details(raw.getvalue())
        self.assertEqual(info["title"], "Fixture")
        self.assertEqual(info["page_count"], 1)
        self.assertFalse(info["has_text"])
        self.assertFalse(content.strip())

    def test_pdf_selects_only_relevant_pages(self):
        from pypdf import PdfWriter

        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        raw = io.BytesIO()
        writer.write(raw)
        pages = ["title", "unrelated", "Boschi report", "other"]
        with patch("caduti_fonti_report.document_analysis.bibliographic_acquisition._extract",
                   return_value=(chr(12).join(pages), [0, 6, 16, 29], [])):
            content, info = _pdf_details(raw.getvalue(), ["Boschi"])
        self.assertEqual(content, "title" + chr(12) + "Boschi report")
        self.assertEqual([p["page"] for p in info["selected_pages"]], [1, 3])

    def test_success_never_uses_browser(self):
        browser = Mock()
        self.run_plan(plan("a"), http=Mock(return_value="ok"), browser=browser)
        browser.assert_not_called()

    def test_hash_bound_capture_recovers_content_without_repeating_request(self):
        capture = self.ledger.with_name("capture.html")
        http = Mock(return_value="<html><body>fixture text</body></html>")
        first = self.run_plan(plan("a", browser=False, budget=1), http=http, capture_path=capture)
        self.assertEqual(first["results"][0]["status"], "success")
        expected = capture.read_text(encoding="utf-8")
        recovered = self.run_plan(plan("a", browser=False, budget=1), http=http, capture_path=capture)
        self.assertEqual(recovered["results"][0]["status"], "success")
        self.assertTrue(recovered["results"][0]["recovered_capture"])
        self.assertEqual(recovered["results"][0]["content"], expected)
        self.assertEqual(recovered["requests_used"], 1)
        http.assert_called_once()
        capture.write_text("tampered", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_plan(plan("a", browser=False, budget=1), http=http, capture_path=capture)

    def test_existing_detail_helper_does_not_bypass_http_denial(self):
        error = HTTPError("https://example.test/a", 403, "denied", {}, io.BytesIO())
        with patch("caduti_fonti_report.connectors.storia_memoria_bo_executor.secure_urlopen", side_effect=error):
            with patch("caduti_fonti_report.connectors.storia_memoria_bo_executor._get_playwright_factory") as browser:
                with self.assertRaises(HTTPError):
                    fetch_storia_memoria_bo_detail_html("https://example.test/a", timeout=1)
                browser.assert_not_called()
