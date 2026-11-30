from __future__ import annotations

import json
import sqlite3
import subprocess
import unittest

from caduti_fonti_report.document_analysis.bibliographic_campaign import run_campaign
from caduti_fonti_report.document_analysis.bibliographic_independent_catalog import independent_catalog_audit
from tests.test_bibliographic_institutional_evidence import LAUNCHER, InstitutionalEvidenceTests


class IndependentCatalogTests(unittest.TestCase):
    def setUp(self):
        self.fixture = InstitutionalEvidenceTests(methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.query = "Dizionario della Resistenza nell Emilia nord occidentale"
        self.config = {"authorized": True, "source_id": "open_library", "queries": [self.query],
                       "max_requests": 1, "max_pages": 1}
        self.config_path = self.root / "config.json"
        self.config_path.write_text(json.dumps(self.config), encoding="utf-8")
        self.campaign_root = self.root / "campaign"
        self.manifest = {"publication_manifest": self.fixture.manifest,
                         "campaign_config_path": str(self.config_path),
                         "campaign_report_path": str(self.campaign_root / "report.json"),
                         "campaign_ledger_path": str(self.campaign_root / "discovery.sqlite")}

    def test_work_level_title_match_does_not_attest_edition_extent(self):
        run_campaign(self.config, self.campaign_root, fetch=lambda _: {"docs": [
            {"key": "/works/OL123W", "title": self.query, "author_name": ["Fabrizio Achilli"]}]},
            pause=lambda _: None)
        result = independent_catalog_audit(self.manifest)
        self.assertEqual(result["query_status"], "work_leads_require_edition_resolution")
        self.assertEqual(result["work_leads"][0]["title_relation"], "same_normalized_title_candidate")
        self.assertEqual(result["work_leads"][0]["edition_extent_status"], "not_attested")
        self.assertEqual(result["qualified_complete_monograph_count"], 0)
        self.assertIsNone(result["source_document_id"])

    def test_failed_attempt_is_not_zero_result_and_launcher_reads_ledger(self):
        def timeout(_url):
            raise TimeoutError("fixture timeout")

        run_campaign(self.config, self.campaign_root, fetch=timeout, pause=lambda _: None)
        manifest_path = self.root / "audit-manifest.json"
        manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "independent-catalog-audit",
                                 "--input", str(manifest_path)], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["query_status"], "transport_failed")
        self.assertEqual(output["independent_extent_status"], "missing")
        self.assertEqual(output["attempt_count"], 1)
        self.assertFalse(output["claim_eligible"])

    def test_tampered_report_query_or_ledger_fails_closed(self):
        run_campaign(self.config, self.campaign_root, fetch=lambda _: {"docs": []}, pause=lambda _: None)
        report_path = self.campaign_root / "report.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report["outcomes"][0]["query"] = "other"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "binding mismatch"):
            independent_catalog_audit(self.manifest)
        report["outcomes"][0]["query"] = self.query
        report_path.write_text(json.dumps(report), encoding="utf-8")
        with sqlite3.connect(self.campaign_root / "discovery.sqlite") as db:
            db.execute("DELETE FROM calls")
        with self.assertRaisesRegex(ValueError, "ledger mismatch"):
            independent_catalog_audit(self.manifest)


if __name__ == "__main__":
    unittest.main()
