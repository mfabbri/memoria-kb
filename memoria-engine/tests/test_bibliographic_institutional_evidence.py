from __future__ import annotations

import os
import sys
import hashlib
import json
import subprocess
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_acquisition import acquisition_draft
from caduti_fonti_report.document_analysis.bibliographic_discovery import catalog_snapshot
from caduti_fonti_report.document_analysis.bibliographic_institutional_evidence import (
    institutional_evidence,
    publication_source_packet,
)
from caduti_fonti_report.document_analysis.bibliographic_publication_audit import publication_dossier
from tests.test_bibliographic_publication_audit import pdf_bytes

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = Path(sys.executable).with_name("memoria.exe" if os.name == "nt" else "memoria")
PAGE_URL = "https://istoreco.re.it/ecco-il-dizionario-della-resistenza-nellemilia-occidentale/"


class InstitutionalEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp-tests")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        pdf = self.root / "book.pdf"
        pdf.write_bytes(pdf_bytes("Dizionario della Resistenza nell Emilia nord occidentale",
                                  "Autori: Fabrizio Achilli Progetto di ricerca", "1 Abbreviazioni p.1"))
        snapshot = self.root / "snapshot.json"
        catalog_snapshot(snapshot, {"editions": [{"edition_id": "edition:1",
            "title": "Dizionario della Resistenza nell Emilia nord occidentale",
            "authors": ["Fabrizio Achilli"], "document_type": "digital_monograph_pdf"}],
            "holdings": [{"holding_id": "holding:1", "edition_id": "edition:1",
                          "source_id": "istoreco_cne", "source_record_id": "record:1",
                          "record_url": PAGE_URL}]},
            [{"asset_id": "asset:1", "holding_id": "holding:1", "download_permission": "ALLOWED",
              "access_status": "FULL_TEXT_AVAILABLE", "evidence_url": "https://www.istoreco.re.it/book.pdf"}])
        draft = acquisition_draft({"catalog_snapshot_path": str(snapshot), "holding_id": "holding:1",
                                   "asset_id": "asset:1", "local_path": str(pdf),
                                   "rights_basis_url": PAGE_URL})["approval_draft"]
        self.draft_path = self.root / "draft.json"
        self.draft_path.write_text(json.dumps(draft), encoding="utf-8")
        dossier = publication_dossier(draft, index_pages=[3], credits_page=2)
        self.dossier_path = self.root / "dossier.json"
        self.dossier_path.write_text(json.dumps(dossier), encoding="utf-8")
        self.page_path = self.root / "page.json"
        self.ledger_path = self.root / "ledger.json"
        self.page = {"type": "InstitutionalPageObservation", "source_id": "istoreco_cne",
                     "page_url": PAGE_URL, "observed_at": datetime.now(UTC).isoformat(),
                     "retrieval_method": "web_cached_page", "attempt": 1,
                     "article_title": "Ecco il Dizionario della Resistenza nell Emilia occidentale",
                     "assertions": [{"field": "publication_title",
                                     "value": "Dizionario della Resistenza nell Emilia occidentale",
                                     "quote": "E uscito il Dizionario della Resistenza nell Emilia occidentale",
                                     "source_line": 30},
                                    {"field": "pdf_access", "value": "consultable_and_downloadable",
                                     "quote": "Il Dizionario e consultabile e scaricabile in formato pdf",
                                     "source_line": 35}],
                     "page_extent_statement": None, "editorial_credits_statement": None,
                     "source_document_id": None, "review_status": "unreviewed", "claim_eligible": False}
        self.write_page_and_ledger()
        self.manifest = {"page_evidence_path": str(self.page_path),
                         "access_ledger_path": str(self.ledger_path),
                         "draft_path": str(self.draft_path), "dossier_path": str(self.dossier_path)}

    def write_page_and_ledger(self):
        raw = json.dumps(self.page, ensure_ascii=False).encode()
        self.page_path.write_bytes(raw)
        ledger = {"type": "OnlineSourceAccessLedger", "source_id": "istoreco_cne",
                  "page_url": PAGE_URL, "attempts": [{"attempt": 1,
                  "result": "cached_web_result_observed", "download_started": False}],
                  "page_evidence_sha256": hashlib.sha256(raw).hexdigest(),
                  "further_attempts_authorized": False}
        self.ledger_path.write_text(json.dumps(ledger), encoding="utf-8")

    def test_title_variant_access_and_missing_extent_stay_unqualified(self):
        evidence = institutional_evidence(self.manifest)
        self.assertEqual(len(evidence["assertions"]), 2)
        packet = publication_source_packet(self.manifest)
        self.assertEqual(packet["title_relation"], "different_titles_unresolved")
        self.assertTrue(packet["pdf_access_stated_on_cached_page"])
        self.assertFalse(packet["pdf_link_current_page_verified"])
        self.assertEqual(packet["extent_status"], "not_stated_on_page")
        self.assertEqual(packet["qualified_complete_monograph_count"], 0)
        self.assertFalse(packet["full_text_verified"])
        self.assertFalse(packet["claim_eligible"])
        self.assertFalse((self.root / "evidence.sqlite").exists())

    def test_attested_extent_match_or_conflict_is_only_candidate(self):
        self.page["page_extent_statement"] = {"pages": 3, "quote": "3 pages", "source_line": 40}
        self.write_page_and_ledger()
        packet = publication_source_packet(self.manifest)
        self.assertEqual(packet["extent_status"], "physical_page_count_matches_statement_candidate")
        self.assertEqual(packet["qualified_complete_monograph_count"], 0)
        self.page["page_extent_statement"] = {"pages": 9, "quote": "9 pages", "source_line": 40}
        self.write_page_and_ledger()
        packet = publication_source_packet(self.manifest)
        self.assertEqual(packet["extent_status"], "physical_page_count_conflicts_with_statement")

    def test_tampering_page_ledger_dossier_or_binding_fails_closed(self):
        self.page_path.write_bytes(self.page_path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "ledger mismatch"):
            institutional_evidence(self.manifest)
        self.write_page_and_ledger()
        dossier = json.loads(self.dossier_path.read_text(encoding="utf-8"))
        dossier["page_count"] = 9
        self.dossier_path.write_text(json.dumps(dossier), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Dossier digest mismatch"):
            publication_source_packet(self.manifest)
        dossier["page_count"] = 3
        self.dossier_path.write_text(json.dumps(dossier), encoding="utf-8")
        draft = json.loads(self.draft_path.read_text(encoding="utf-8"))
        draft["expected_sha256"] = "0" * 64
        self.draft_path.write_text(json.dumps(draft), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Draft does not match"):
            publication_source_packet(self.manifest)

    def test_launcher_evidence_and_packet(self):
        manifest_path = self.root / "manifest.json"
        manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        for command in ("institutional-evidence", "publication-source-packet"):
            completed = subprocess.run([str(LAUNCHER), "bibliography", command, "--input", str(manifest_path)],
                                       capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertFalse(json.loads(completed.stdout)["claim_eligible"])
        self.assertFalse((self.root / "evidence.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
