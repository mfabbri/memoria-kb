from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from caduti_fonti_report.document_analysis.legacy_ocr_bridge import bridge_legacy_ocr
from caduti_fonti_report.document_analysis.research_import import retrieve_source_research
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore


class LegacyOcrBridgeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.originals = self.root / "originals"
        self.processed = self.root / "processed"
        self.originals.mkdir()
        self.processed.mkdir()
        self.original = self.originals / "scan-0001.jpg"
        self.original.write_bytes(b"synthetic JPEG bytes")
        self.original_hash = hashlib.sha256(self.original.read_bytes()).hexdigest()
        self.document_id = "offline:" + self.original_hash[:16]
        self.sidecar = self.originals / "scan-0001.jpg.document.yaml"
        self.sidecar.write_text(yaml.safe_dump({
            "document_id": self.document_id, "source_id": "offline", "title": "Synthetic scan",
            "file": str(self.original), "sha256": self.original_hash,
            "archival_reference": "RH TEST", "review_status": "unreviewed",
        }), encoding="utf-8")
        self.text_path = self.processed / "scan-0001.text.json"
        self.metadata_path = self.processed / "scan-0001.metadata.json"
        self.metadata_path.write_text(json.dumps({"source_document_id": self.document_id,
            "source_id": "offline", "sha256": self.original_hash,
            "raw_file": self.original.name}), encoding="utf-8")
        text = "Diagnostic OCR text; no validation."
        self.text_path.write_text(json.dumps({"@type": "ProcessedDocumentText",
            "source_document_id": self.document_id, "source_id": "offline", "raw_file": self.original.name,
            "metadata_file": str(self.metadata_path), "text": text,
            "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "page_id": "p1",
            "ocr_engine": "tesseract", "ocr_quality_status": "diagnostic_insufficient",
            "review_status": "unreviewed", "ocr_run_provenance": {
                "source_document_id": self.document_id,
                "source_image": {"sha256_before": self.original_hash, "sha256_after": self.original_hash},
                "selected_input": {"sha256": self.original_hash}}}), encoding="utf-8")
        self.pilot = self.root / "pilot-manifest.json"
        evidence = {"@type": "OcrPageEvidence", "page_id": "p1", "source_document_id": self.document_id,
            "source_image_hash": self.original_hash, "engine": "PP-OCRv5", "language": "deu",
            "source_page": {"page_id": "p1", "original_page": {"source_file": str(self.original),
                "source_image_hash": self.original_hash}}, "regions": [{"region_id": "r1", "text": "OCR?"}]}
        self.pilot.write_text(json.dumps({"@type": "OcrTransformPilot", "schema_version": "1.0",
            "pages": [{"page_id": "p1", "variants": [{"variant_id": "raw", "ocr_outputs": [
                {"target": "full_page", "structured_evidence": evidence},
                {"target": "tile", "tile_id": "tile-1", "structured_evidence": {**evidence, "page_id": "p1-tile"}}
            ]}]}]}), encoding="utf-8")
        self.registry = self.root / "registry.yml"
        self.registry.write_text("enabled_sources:\n  - offline\nsources:\n  - id: offline\n", encoding="utf-8")
        self.database = self.root / "isolated.sqlite"
        SQLiteEvidenceStore(self.database).init_schema()
        self.output = self.root / "bridge-output"

    def run_bridge(self, **overrides):
        args = {"original_root": self.originals, "processed_root": self.processed,
            "pilot_manifest": self.pilot, "database_path": self.database,
            "output_dir": self.output, "source_id": "offline", "archival_reference": "RH TEST",
            "access_date": "2026-12-24T12:00:00Z", "sources_registry": self.registry}
        return bridge_legacy_ocr(**(args | overrides))

    def test_preview_apply_retry_retrieval_and_no_promotion(self):
        before = self.database.read_bytes()
        preview = self.run_bridge()
        self.assertEqual(preview["status"], "would_register")
        self.assertEqual(preview["manifest"]["counts"], {"originals": 1,
            "processed_document_text": 1, "ocr_page_evidence": 2, "images_with_ocr": 1,
            "images_without_ocr": 0})
        self.assertEqual(before, self.database.read_bytes())
        applied = self.run_bridge(apply=True, expected_preview_sha256=preview["manifest_sha256"])
        self.assertEqual(applied["status"], "registered")
        memory = retrieve_source_research(database=self.database, document_id=self.document_id)
        self.assertIsNotNone(memory["source_document"])
        self.assertEqual(len(memory["stored_records"]), 3)
        self.assertEqual({r["record_kind"] for r in memory["stored_records"]},
                         {"legacy_ocr_diagnostic"})
        for record in memory["stored_records"]:
            self.assertFalse(record["payload"]["claim_eligible"])
            self.assertFalse(record["payload"]["machine_pass"])
            self.assertFalse(record["payload"]["human_verified"])
        retry = self.run_bridge(apply=True, expected_preview_sha256=preview["manifest_sha256"])
        self.assertEqual(retry["status"], "already_registered")
        self.assertEqual(len(retrieve_source_research(database=self.database,
                         document_id=self.document_id)["stored_records"]), 3)

    def test_reuses_exact_existing_document_and_reports_mismatch(self):
        from caduti_fonti_report.document_analysis.local_source_registration import register_local_source_document
        register_local_source_document(database_path=self.database, file_path=self.original,
            source_id="offline", title="Synthetic scan", access_date="2026-12-24",
            archival_reference="RH TEST", sources_registry=self.registry, apply=True,
            timestamp="2026-12-24T12:00:00Z")
        preview = self.run_bridge()
        self.assertEqual(preview["manifest"]["resolved_document_ids"][self.document_id],
                         "local-source:" + hashlib.sha256(json.dumps(
                             ["offline", self.original_hash],
                             separators=(",", ":")).encode()).hexdigest())
        digest = preview["manifest_sha256"]
        self.assertEqual(self.run_bridge(apply=True, expected_preview_sha256=digest)["status"], "registered")
        self.assertEqual(self.run_bridge(apply=True, expected_preview_sha256=digest)["status"], "already_registered")

    def test_apply_requires_current_preview_digest_and_failed_publish_keeps_database_clean(self):
        preview = self.run_bridge()
        with self.assertRaisesRegex(ValueError, "expected-preview-sha256"):
            self.run_bridge(apply=True)
        before = self.database.read_bytes()
        from unittest.mock import patch
        with patch("caduti_fonti_report.document_analysis.legacy_ocr_bridge.os.rename", side_effect=PermissionError("blocked")):
            with self.assertRaises(PermissionError):
                self.run_bridge(apply=True, expected_preview_sha256=preview["manifest_sha256"])
        self.assertEqual(before, self.database.read_bytes())
        self.assertFalse(self.output.exists())

    def test_mismatched_processed_text_identity_is_reported_incompatible(self):
        payload = json.loads(self.text_path.read_text(encoding="utf-8"))
        payload["source_id"] = "other"
        payload["ocr_run_provenance"]["source_document_id"] = "other:document"
        self.text_path.write_text(json.dumps(payload), encoding="utf-8")
        preview = self.run_bridge()
        self.assertEqual(preview["manifest"]["counts"]["processed_document_text"], 0)
        self.assertTrue(any("source_id differs" in item["reason"]
                            for item in preview["manifest"]["incompatible_artifacts"]))

    def test_tampered_original_or_ocr_provenance_is_not_attested(self):
        self.original.write_bytes(b"changed bytes")
        result = self.run_bridge()
        self.assertEqual(result["status"], "blocked_no_compatible_originals")
        self.assertEqual(result["counts"]["originals"], 0)
        self.assertTrue(any("SHA-256" in item["reason"] for item in result["incompatible_artifacts"]))


if __name__ == "__main__":
    unittest.main()
