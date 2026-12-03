from __future__ import annotations

import hashlib
import json
import subprocess
import unittest
from datetime import UTC, datetime, timedelta

from caduti_fonti_report.document_analysis.bibliographic_review_handoff import review_handoff, review_preflight
from tests.test_bibliographic_institutional_evidence import LAUNCHER, InstitutionalEvidenceTests


class ReviewHandoffTests(unittest.TestCase):
    def setUp(self):
        self.fixture = InstitutionalEvidenceTests(methodName="test_title_variant_access_and_missing_extent_stay_unqualified")
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.manifest = self.fixture.manifest

    def test_handoff_and_blocked_realistic_preflight(self):
        handoff = review_handoff(self.manifest)
        self.assertEqual(len(handoff["review_questions"]), 4)
        self.assertEqual(handoff["qualified_complete_monograph_count"], 0)
        self.assertFalse(handoff["acquisition_request"]["approved"])
        result = review_preflight({"manifest": self.manifest,
                                   "approval": handoff["acquisition_request"]})
        self.assertEqual(result["status"], "blocked")
        self.assertIn("specific_approval_missing", result["reasons"])
        self.assertFalse(result["applied"])

    def test_exact_binding_and_positive_preflight_remain_preview_only(self):
        request = review_handoff(self.manifest)["acquisition_request"]
        request.update(approved=True, approval_id="fixture-review-1", reviewer_id="fixture-reviewer",
                       unresolved_items_acknowledged=True,
                       decision_at=datetime.now(UTC).isoformat(),
                       expires_at=(datetime.now(UTC) + timedelta(days=1)).isoformat())
        result = review_preflight({"manifest": self.manifest, "approval": request})
        self.assertEqual(result["status"], "ready_for_preview")
        self.assertIsNone(result["source_document_id"])
        request["asset_id"] = "other"
        with self.assertRaisesRegex(ValueError, "binding mismatch"):
            review_preflight({"manifest": self.manifest, "approval": request})

    def test_saved_packet_tamper_and_launcher(self):
        from caduti_fonti_report.document_analysis.bibliographic_institutional_evidence import publication_source_packet

        packet_path = self.fixture.root / "packet.json"
        packet = publication_source_packet(self.manifest)
        packet_path.write_text(json.dumps(packet), encoding="utf-8")
        self.manifest["packet_path"] = str(packet_path)
        manifest_path = self.fixture.root / "review-manifest.json"
        manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "review-handoff", "--input", str(manifest_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        handoff = json.loads(result.stdout)
        self.assertEqual(handoff["packet_sha256"], packet["packet_sha256"])
        preflight_path = self.fixture.root / "preflight.json"
        preflight_path.write_text(json.dumps({"manifest": self.manifest,
                                              "approval": handoff["acquisition_request"]}), encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "review-preflight", "--input", str(preflight_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "blocked")
        packet["institutional_title"] = "tampered"
        packet_path.write_text(json.dumps(packet), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "differs"):
            review_handoff(self.manifest)

    def test_supplied_independent_record_is_attributed_in_handoff(self):
        record = self.fixture.root / "edition-record.txt"
        record.write_text("Titolo:\n\tDizionario della Resistenza\nDescrizione fisica:\n\t82 p.\n",
                          encoding="utf-8")
        supplied = {"source_id": "catalog:fixture", "source_record_id": "record:fixture",
                    "source_url": "https://example.invalid/record", "record_path": str(record),
                    "expected_sha256": hashlib.sha256(record.read_bytes()).hexdigest()}
        manifest_path = self.fixture.root / "supplied-record-manifest.json"
        manifest_path.write_text(json.dumps({**self.manifest, "independent_record_manifest": supplied}),
                                 encoding="utf-8")
        result = subprocess.run([str(LAUNCHER), "bibliography", "review-handoff", "--input", str(manifest_path)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        handoff = json.loads(result.stdout)
        self.assertEqual(handoff["supplied_independent_record"]["fields"]["physical_description"][0]["value"], "82 p.")
        self.assertEqual(handoff["publication_scope_status"], "undetermined")
        record.write_text("changed", encoding="utf-8")
        self.assertEqual(subprocess.run([str(LAUNCHER), "bibliography", "review-handoff", "--input",
                                         str(manifest_path)], capture_output=True, text=True, check=False).returncode, 2)


if __name__ == "__main__":
    unittest.main()
