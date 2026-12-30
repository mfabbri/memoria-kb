from __future__ import annotations

import os
import sys
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_discovery import (
    RateLimitedError,
    assess_asset,
    bounded_request,
    campaign_checkpoint,
    campaign_plan,
    campaign_status,
    catalog_query,
    catalog_snapshot,
    federate,
    open_library_search,
    rank_editions,
    reserve_campaign_request,
)
from caduti_fonti_report.document_analysis.bibliographic_preview import build_bibliographic_preview

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")


def record(source: str, record_id: str, isbn: str) -> dict:
    return {"source_id": source, "source_record_id": record_id, "title": "Resistenza in Romagna",
            "identifiers": {"ISBN": isbn}, "institution": source, "record_url": f"https://example.org/{record_id}"}


class BibliographicDiscoveryTests(unittest.TestCase):
    def test_variant_search_preserves_source_assertions_holdings_and_conflicts(self):
        primary = record("fixture_a", "record1", "111")
        variant = {**record("fixture_b", "record2", "111"), "title": "Variante del titolo"}
        similar = {**record("fixture_c", "record3", ""), "title": "Variante del titolo", "identifiers": {}}
        preview = build_bibliographic_preview({"schema_version": "1", "records": [primary, variant, similar]})
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            path = Path(temp) / "catalog.json"
            catalog_snapshot(path, preview, [])
            original = path.read_bytes()
            result = catalog_query(path, "VARIANTE")
            self.assertEqual(len(result["editions"]), 2)
            combined = next(row for row in result["matches"] if len(row["holdings"]) == 2)
            self.assertEqual(combined["edition"]["metadata_conflicts"], ["title"])
            assertion = combined["matched_titles"][0]["assertions"][0]
            self.assertEqual(assertion["source_id"], "fixture_b")
            self.assertEqual(assertion["source_record_id"], "record2")
            self.assertEqual(assertion["record_url"], variant["record_url"])
            self.assertEqual(assertion["review_status"], "unreviewed")
            self.assertEqual(assertion["confidence"], "unknown")
            self.assertEqual(assertion["method"], "source_metadata")
            self.assertEqual(len(catalog_query(path, "Resistenza")["editions"]), 1)
            self.assertEqual(result["snapshot"]["snapshot_sha256"],
                             json.loads(original)["snapshot_sha256"])
            self.assertFalse(result["network_used"])
            self.assertEqual(path.read_bytes(), original)
            data = json.loads(original)
            data["preview"]["metadata_assertions"][0]["value"] = "altered"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "snapshot"):
                catalog_query(path, "Variante")

    def test_legacy_catalog_matches_primary_title_without_inventing_attribution(self):
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            path = Path(temp) / "legacy.json"
            edition = {"edition_id": "legacy:1", "title": "Titolo legacy"}
            catalog_snapshot(path, {"editions": [edition]}, [])
            result = catalog_query(path, "legacy")
            self.assertEqual(result["editions"], [edition])
            self.assertEqual(result["matches"][0]["matched_titles"], [
                {"value": "Titolo legacy", "assertions": []}])
            self.assertEqual(result["matches"][0]["holdings"], [])

    def test_retry_counts_429_and_respects_budget(self) -> None:
        calls = []

        def fetch() -> dict:
            calls.append(1)
            if len(calls) == 1:
                raise RateLimitedError(2)
            return {"docs": []}

        budget = {"used": 0, "limit": 2}
        delays = []
        self.assertEqual(bounded_request(fetch, budget=budget, pause=delays.append), {"docs": []})
        self.assertEqual((budget["used"], delays), (2, [2]))
        with self.assertRaises(ValueError):
            bounded_request(fetch, budget=budget)

    def test_adapter_pagination_and_work_is_not_edition(self) -> None:
        pages = [{"docs": [{"key": "/works/OL1W", "title": "Opera", "isbn": ["1"]},
                            {"key": "/works/OL2W", "title": "Altra"}]}, {"docs": []}]
        result = open_library_search("Romagna", lambda _q, page: pages[page - 1], page_size=2)
        self.assertEqual(result["pages"], [1, 2])
        self.assertEqual(result["records"][0]["isbn_candidates"], ["1"])
        self.assertNotIn("identifiers", result["records"][0])
        with self.assertRaises(ValueError):
            open_library_search("x", lambda _q, _page: {"docs": "bad"})

    def test_federation_partial_and_conservative_dedup(self) -> None:
        def failing(_query: str) -> dict:
            raise TimeoutError()

        result = federate([{"source_id": "a", "query": "x"}, {"source_id": "b", "query": "x"},
                           {"source_id": "c", "query": "x"}],
                          {"a": failing, "b": lambda _q: {"records": [record("b", "1", "111"),
                                                                    record("b", "2", "222")]},
                           "c": lambda _q: {"records": [record("c", "3", "111")]}}, max_requests=2)
        self.assertEqual([x["status"] for x in result["outcomes"]], ["ERROR", "OK", "BUDGET_EXHAUSTED"])
        self.assertEqual(result["preview"]["counts"], {"editions": 2, "holdings": 2})
        self.assertEqual(result["requests_reserved"], 2)

    def test_availability_and_catalog_snapshot(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            path = Path(temp) / "discovery.json"
            preview = {"editions": []}
            assets = [{"asset_id": "asset:1", "access_status": "FULL_TEXT_AVAILABLE",
                       "text_status": "SCAN_ONLY", "download_permission": "UNKNOWN"}]
            result = catalog_snapshot(path, preview, assets)
            self.assertEqual(result["assets"][0]["verification_status"], "UNVERIFIED")
            fixture = assess_asset({"asset_id": "fixture", "verified_at": "2026-11-29T00:00:00Z",
                                    "method": "fixture", "evidence_url": "https://example.org/book.pdf",
                                    "probe_receipt": {"status_code": 200, "final_url": "https://example.org/book.pdf",
                                                      "content_type": "application/pdf"}})
            self.assertTrue(fixture["probe_fixture_passed"])
            self.assertEqual(fixture["verification_status"], "UNVERIFIED")
            self.assertEqual(result, catalog_snapshot(path, preview, assets))
            with self.assertRaises(ValueError):
                catalog_snapshot(path, preview, [{"asset_id": "different"}])
            with self.assertRaises(ValueError):
                assess_asset({"asset_id": "bad", "access_status": "MAGIC"})
            self.assertEqual(catalog_query(path, "absent")["editions"], [])

    def test_campaign_reservation_survives_resume_and_budget(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            db = Path(temp) / "campaign.sqlite"
            config = {"queries": ["x"], "offline_fixture": True}
            first = campaign_checkpoint(db, "campaign", config, "attempt-1", max_attempts=1)
            again = campaign_checkpoint(db, "campaign", config, "attempt-1", max_attempts=1)
            blocked = campaign_checkpoint(db, "campaign", config, "attempt-2", max_attempts=1)
            self.assertEqual((first["status"], again["status"], blocked["status"]),
                             ("reserved", "reserved", "budget_exhausted"))
            self.assertEqual(campaign_checkpoint(db, "campaign", config, "attempt-1",
                                                 max_attempts=1, outcome="completed")["status"], "completed")
            with self.assertRaises(ValueError):
                campaign_checkpoint(db, "campaign", {"queries": ["changed"]}, "attempt-1", max_attempts=1)
            self.assertEqual(campaign_status(db, "campaign")["attempts_consumed"], 1)
            with self.assertRaises(ValueError):
                campaign_checkpoint(db, "other", {"queries": ["x"]}, "attempt-1", max_attempts=1)
            self.assertEqual(campaign_plan({"sources": ["a"], "queries": ["x"]})["attempt_count"], 1)

    def test_request_budget_persists_and_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            db = Path(temp) / "campaign.sqlite"
            campaign_checkpoint(db, "c", {"offline_fixture": True, "max_requests": 1}, "a", max_attempts=1)
            first = reserve_campaign_request(db, "c", "a", "req-1", max_requests=1)
            same = reserve_campaign_request(db, "c", "a", "req-1", max_requests=1)
            blocked = reserve_campaign_request(db, "c", "a", "req-2", max_requests=1)
            self.assertEqual((first["status"], same["status"], blocked["status"]),
                             ("reserved", "already_reserved", "budget_exhausted"))
            self.assertEqual(campaign_status(db, "c")["requests_consumed"], 1)

    def test_rank_and_launcher(self) -> None:
        preview = {"editions": [{"edition_id": "b", "title": "Romagna"},
                                {"edition_id": "a", "title": "Altro"}]}
        self.assertEqual(rank_editions(preview, ["Romagna"])[0]["edition_id"], "b")
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            source = Path(temp) / "rank.json"
            source.write_text(json.dumps({"preview": preview, "terms": ["Romagna"]}), encoding="utf-8")
            result = subprocess.run([str(LAUNCHER), "bibliography", "rank", "--input", str(source)],
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["llm_tokens"], 0)

    def test_other_launcher_paths(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests") as temp:
            folder = Path(temp)
            source = folder / "input.json"

            def run(command: str, payload: dict, *extra: str) -> dict:
                source.write_text(json.dumps(payload), encoding="utf-8")
                completed = subprocess.run([str(LAUNCHER), "bibliography", command,
                                            "--input", str(source), *extra], capture_output=True, text=True, check=False)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                return json.loads(completed.stdout)

            adapter = run("adapter-preview", {"query": "Romagna", "pages": [{"docs": [
                {"key": "/works/OL1W", "title": "Resistenza"}]}]})
            self.assertEqual(adapter["search"]["request_count"], 1)
            federated = run("federate", {"queries": [{"source_id": "a", "query": "x"}],
                                         "providers": {"a": {"records": [record("a", "1", "111")]}},
                                         "max_requests": 1})
            self.assertEqual(federated["preview"]["counts"]["editions"], 1)
            catalog = folder / "discovery.json"
            availability = run("availability", {"preview": federated["preview"],
                                            "assets": [{"asset_id": "asset:1"}]}, "--catalog", str(catalog))
            self.assertTrue(catalog.exists())
            self.assertEqual(availability["assets"][0]["access_status"], "ACCESS_UNVERIFIED")
            campaign = run("campaign", {"campaign_id": "pilot", "config": {"q": "x", "offline_fixture": True, "max_requests": 1}, "max_attempts": 1},
                           "--database", str(folder / "campaign.sqlite"), "--attempt-id", "a1")
            self.assertEqual(campaign["status"], "reserved")
            debit = run("campaign-request", {"campaign_id": "pilot", "attempt_id": "a1",
                                             "request_id": "r1", "max_requests": 1},
                        "--database", str(folder / "campaign.sqlite"))
            self.assertEqual(debit["requests_consumed"], 1)
            status = run("campaign-status", {"campaign_id": "pilot"}, "--database", str(folder / "campaign.sqlite"))
            self.assertEqual(status["attempts_consumed"], 1)
            query = run("catalog-query", {"term": "Resistenza"}, "--catalog", str(catalog))
            self.assertEqual(len(query["editions"]), 1)


if __name__ == "__main__":
    unittest.main()
